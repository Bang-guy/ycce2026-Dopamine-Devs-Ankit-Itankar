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
from backend.schemas.common import Point3D, SourceMode
from backend.schemas.detection import (
    DetectionAnalyzeRequest,
    DetectionResultResponse,
    SensorPosition,
    SignalType,
)
from backend.services.engine_http import request_engine_json
from backend.services.mission_service import get_mission_or_404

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
        return data.tolist(), rate, None, {"verified": True, "preset": preset}

    if preset == "preset:floodwater_noise":
        rate = sampling_rate_hz or 1000.0
        data = 0.4 * rng.standard_normal((2048, n_channels))
        return data.tolist(), rate, None, {"verified": True, "preset": preset}

    # Default: "preset:tdoa_impulse" (controlled 48 kHz impulse from known subsurface point)
    rate = 48000.0
    truth = Point3D(x=1.0, y=1.0, z=-2.0)
    n_samples = 4096
    t = np.arange(n_samples, dtype=np.float64) / rate
    pulse_center_s = 0.025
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
    return np.column_stack(cols).tolist(), rate, truth, {"verified": True, "preset": preset}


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
            result = DetectionResultResponse(
                mission_id=payload.mission_id,
                source_mode=SourceMode.LIVE,
                synthetic_data=bool(raw.get("synthetic_data", payload.synthetic_data)),
                warnings=list(raw.get("warnings", [])),
                detected=bool(raw.get("detected", False)),
                coordinates=Point3D.model_validate(raw["coordinates"])
                if raw.get("coordinates") is not None
                else None,
                uncertainty_radius_m=raw.get("uncertainty_radius_m"),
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
        return result
