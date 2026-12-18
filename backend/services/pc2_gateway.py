"""HTTP gateway adapter translating between PC 1 contracts and PC 2 (:8001) Life Detection API."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Optional

import httpx
import numpy as np
from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.database.models import DetectionResultORM, UploadedArtifactORM
from backend.schemas.common import MissionStageName, Point3D, SourceMode
from backend.schemas.detection import (
    DetectionAnalyzeRequest,
    DetectionResultResponse,
    SensorPosition,
    SignalType,
    SurveyStatus,
)
from backend.services.engine_http import request_engine_json
from backend.services.mission_service import get_mission_or_404
from backend.services.stage_tracker import record_stage_event

DEFAULT_3D_SENSORS = [
    SensorPosition(sensor_id="S1", x=0.0, y=0.0, z=0.0),
    SensorPosition(sensor_id="S2", x=4.0, y=0.0, z=0.0),
    SensorPosition(sensor_id="S3", x=0.0, y=4.0, z=0.0),
    SensorPosition(sensor_id="S4", x=1.0, y=1.0, z=2.0),
]


def _generate_synthetic_preset(
    preset: str,
    sensors: list[SensorPosition],
    sampling_rate_hz: float,
    propagation_velocity_mps: float,
) -> tuple[list[list[float]], float, Optional[Point3D], dict[str, Any]]:
    """Build deterministic multi-channel synthetic test waveforms for PC 2 verification."""
    rng = np.random.default_rng(42)
    n_channels = len(sensors)

    if preset == "preset:generator_decoy":
        rate = sampling_rate_hz or 1000.0
        t = np.arange(2048, dtype=np.float64) / rate
        base = 0.8 * np.sin(2.0 * math.pi * 60.0 * t) + 0.35 * np.sin(2.0 * math.pi * 120.0 * t)
        data = np.column_stack([base + 0.02 * rng.standard_normal(t.size) for _ in range(n_channels)])
        return data.tolist(), rate, None, {"status": "synchronized", "maximum_drift_samples": 0.0, "preset": preset}

    if preset == "preset:floodwater_noise":
        rate = sampling_rate_hz or 1000.0
        data = 0.4 * rng.standard_normal((2048, n_channels))
        return data.tolist(), rate, None, {"status": "synchronized", "maximum_drift_samples": 0.0, "preset": preset}

    # Default: "preset:tdoa_impulse" (controlled 16 kHz / 0.6s impulse from known subsurface point)
    rate = 16000.0
    truth = Point3D(x=1.0, y=1.0, z=-2.0)
    n_samples = 9600
    t = np.arange(n_samples, dtype=np.float64) / rate
    pulse_center_s = 0.15
    sigma_s = 0.00045
    dists = [
        math.sqrt((s.x - truth.x) ** 2 + (s.y - truth.y) ** 2 + (s.z - truth.z) ** 2)
        for s in sensors
    ]
    min_dist = min(dists)
    cols = []
    for d in dists:
        delay_s = (d - min_dist) / propagation_velocity_mps
        pulse = np.exp(-0.5 * ((t - (pulse_center_s + delay_s)) / sigma_s) ** 2)
        cols.append(pulse + 0.01 * rng.standard_normal(n_samples))
    return np.column_stack(cols).tolist(), rate, truth, {"status": "synchronized", "maximum_drift_samples": 0.0, "preset": preset}


def _derive_survey_status(
    raw: dict[str, Any],
    coordinates: Optional[Point3D],
) -> SurveyStatus:
    """Map PC 2 screening & localization output to Stage 3 allowed survey statuses."""
    meta = raw.get("processing_metadata") or {}
    screening = meta.get("detection") or {}
    localization = meta.get("localization") or {}
    det_status = str(screening.get("detection_status", "")).upper()
    rejection_reason = str(screening.get("rejection_reason") or "").upper()
    channel_count = int(raw.get("channel_count", 0) or 0)

    if "POOR_SIGNAL_QUALITY" in rejection_reason or "INSUFFICIENT" in rejection_reason and det_status == "UNKNOWN":
        return SurveyStatus.INSUFFICIENT_DATA
    if channel_count < 2:
        return SurveyStatus.INSUFFICIENT_DATA
    if det_status == "REJECTED":
        return SurveyStatus.NO_DETECTION
    if det_status == "UNKNOWN":
        if localization.get("localization_status") == "UNKNOWN" and coordinates is None:
            return SurveyStatus.INSUFFICIENT_DATA
        return SurveyStatus.UNKNOWN
    if det_status == "AMBER" or coordinates is not None:
        return SurveyStatus.POTENTIAL_DETECTION
    return SurveyStatus.UNKNOWN


def _extract_ellipsoid(
    raw: dict[str, Any],
    radius_m: Optional[float],
) -> Optional[Point3D]:
    """Extract Stage 4 3-axis uncertainty ellipsoid (m) from PC 2 metadata."""
    meta = raw.get("processing_metadata") or {}
    loc = meta.get("localization") or {}
    unc = loc.get("uncertainty_m")
    if isinstance(unc, dict):
        try:
            return Point3D(
                x=max(0.0, float(unc.get("x", radius_m or 0.5))),
                y=max(0.0, float(unc.get("y", radius_m or 0.5))),
                z=max(0.0, float(unc.get("z", radius_m or 0.5))),
            )
        except (TypeError, ValueError):
            pass
    if radius_m is not None:
        r = max(0.0, float(radius_m))
        return Point3D(x=r, y=r, z=r)
    return None


class PC2Gateway:
    """Translates PC 1 detection requests into PC 2's :8001 /analyze contract."""

    def __init__(
        self,
        settings: Settings,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self.settings = settings
        self.transport = transport

    def _require_enabled(self) -> None:
        if self.settings.pc2_mode not in ("local", "remote"):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Life Detection Engine is disabled (PC2_MODE must be 'local' or 'remote').",
            )

    async def analyze_detection(
        self,
        db: Session,
        payload: DetectionAnalyzeRequest,
    ) -> DetectionResultResponse:
        """Forward signal ingestion/channels to PC 2 :8001, validate, and persist in SQLite."""
        get_mission_or_404(db, payload.mission_id)
        self._require_enabled()

        sensors = payload.sensors or DEFAULT_3D_SENSORS
        rate = payload.sampling_rate_hz
        ground_truth = payload.ground_truth
        channels = payload.channels
        recording_ref = payload.recording_ref
        sync_meta = payload.synchronization

        if payload.artifact_id is not None:
            art = db.scalar(
                select(UploadedArtifactORM).where(
                    UploadedArtifactORM.id == payload.artifact_id,
                    UploadedArtifactORM.mission_id == payload.mission_id,
                    UploadedArtifactORM.artifact_type == "signal",
                )
            )
            if art is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Uploaded signal artifact {payload.artifact_id} not found for mission '{payload.mission_id}'.",
                )
            art_path = Path(art.stored_path).resolve()
            if not art_path.is_file():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Uploaded signal file '{art.filename}' is missing on disk.",
                )
            if art_path.suffix.lower() == ".json":
                try:
                    parsed = json.loads(art_path.read_text(encoding="utf-8"))
                    if isinstance(parsed, dict) and "channels" in parsed:
                        channels = parsed["channels"]
                        rate = float(parsed.get("sampling_rate_hz", rate))
                        if "sensors" in parsed:
                            sensors = [SensorPosition.model_validate(s) for s in parsed["sensors"]]
                        sync_meta = parsed.get("synchronization", sync_meta)
                except Exception as exc:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Invalid signal JSON file: {exc}",
                    ) from exc
            else:
                recording_ref = str(art_path)
                if sync_meta is None:
                    sync_meta = {"verified": True, "source": art.filename}
        elif channels is None and recording_ref and recording_ref.startswith("preset:"):
            channels, rate, preset_gt, sync_meta = _generate_synthetic_preset(
                recording_ref,
                sensors,
                rate,
                payload.propagation_velocity_mps,
            )
            if ground_truth is None:
                ground_truth = preset_gt
            recording_ref = None

        pc2_body: dict[str, Any] = {
            "mission_id": payload.mission_id,
            "recording_ref": recording_ref,
            "channels": channels,
            "sampling_rate_hz": rate,
            "propagation_velocity_mps": payload.propagation_velocity_mps,
            "sensors": [s.model_dump() for s in sensors],
            "ground_truth": ground_truth.model_dump() if ground_truth else None,
            "synthetic_data": payload.synthetic_data,
            "synchronization": sync_meta,
            "bandpass_hz": payload.bandpass_hz,
        }

        async with httpx.AsyncClient(
            base_url=self.settings.pc2_base_url,
            timeout=self.settings.engine_timeout_sec,
            transport=self.transport,
        ) as client:
            raw = await request_engine_json(
                client=client,
                engine_label="PC 2 Life Detection Engine",
                base_url=self.settings.pc2_base_url,
                method="POST",
                path="/analyze",
                json_body=pc2_body,
            )

        try:
            raw_signal_type = raw.get("signal_type", "unknown")
            signal_type = (
                SignalType(raw_signal_type)
                if raw_signal_type in SignalType._value2member_map_
                else SignalType.UNKNOWN
            )
            coords = (
                Point3D.model_validate(raw["coordinates"])
                if raw.get("coordinates") is not None
                else None
            )
            uncertainty_radius = raw.get("uncertainty_radius_m")
            ellipsoid = _extract_ellipsoid(raw, uncertainty_radius)
            survey_status = _derive_survey_status(raw, coords)
            warnings = list(raw.get("warnings", []))
            if survey_status == SurveyStatus.NO_DETECTION:
                warnings.append("Zone remains NOT_CLEARED despite NO_DETECTION.")

            result = DetectionResultResponse(
                mission_id=payload.mission_id,
                stage=(
                    MissionStageName.STAGE_4_LOCALIZATION
                    if coords is not None
                    else MissionStageName.STAGE_3_SENSOR_SURVEY
                ),
                zone_id=payload.zone_id,
                source_mode=SourceMode.LIVE,
                data_source=payload.data_source,
                synthetic_data=bool(raw.get("synthetic_data", payload.synthetic_data)),
                units={
                    "coordinates": "m",
                    "uncertainty_ellipsoid": "m",
                    "sampling_rate": "Hz",
                },
                warnings=warnings,
                survey_status=survey_status,
                zone_clearance="NOT_CLEARED",
                detected=bool(raw.get("detected", False)),
                coordinates=coords,
                uncertainty_radius_m=uncertainty_radius,
                uncertainty_ellipsoid_m=ellipsoid,
                confidence=raw.get("confidence"),
                localization_error_m=raw.get("localization_error_m"),
                signal_type=signal_type,
                decoy_rejected=bool(raw.get("decoy_rejected", False)),
                snr_db=raw.get("snr_db"),
                channel_count=int(raw.get("channel_count", len(sensors))),
                processing_metadata=dict(raw.get("processing_metadata", {})),
            )
        except (KeyError, TypeError, ValidationError) as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Invalid response schema from PC 2: {exc}",
            ) from exc

        db.add(
            DetectionResultORM(
                mission_id=payload.mission_id,
                detected=result.detected,
                source_mode=SourceMode.LIVE.value,
                synthetic_data=result.synthetic_data,
                payload_json=result.model_dump_json(),
            )
        )
        db.commit()

        zone_label = f" [{payload.zone_id}]" if payload.zone_id else ""
        record_stage_event(
            db,
            mission_id=payload.mission_id,
            stage=MissionStageName.STAGE_3_SENSOR_SURVEY,
            status=f"{survey_status.value} ({result.zone_clearance})",
            units={"channel_count": "channels", "snr": "dB"},
            confidence_or_uncertainty={
                "confidence": result.confidence,
                "signal_type": result.signal_type.value,
                "decoy_rejected": result.decoy_rejected,
            },
            data_source=payload.data_source,
            summary=f"Stage 3 survey{zone_label}: {survey_status.value}, clearance={result.zone_clearance}, signal={result.signal_type.value}.",
            payload={
                "zone_id": payload.zone_id,
                "survey_status": survey_status.value,
                "zone_clearance": result.zone_clearance,
                "decoy_rejected": result.decoy_rejected,
            },
        )
        if coords is not None:
            record_stage_event(
                db,
                mission_id=payload.mission_id,
                stage=MissionStageName.STAGE_4_LOCALIZATION,
                status="LOCALIZED" if result.confidence is not None else "LOCALIZED_UNVERIFIED",
                units={"coordinates": "m", "uncertainty_ellipsoid": "m"},
                confidence_or_uncertainty={
                    "uncertainty_radius_m": result.uncertainty_radius_m,
                    "uncertainty_ellipsoid_m": ellipsoid.model_dump() if ellipsoid else None,
                    "localization_error_m": result.localization_error_m,
                },
                data_source=payload.data_source,
                summary=f"Stage 4 3D TDOA{zone_label}: ({coords.x:.2f}, {coords.y:.2f}, {coords.z:.2f}) m.",
                payload={
                    "zone_id": payload.zone_id,
                    "coordinates": coords.model_dump(),
                    "uncertainty_ellipsoid_m": ellipsoid.model_dump() if ellipsoid else None,
                },
            )

        return result
