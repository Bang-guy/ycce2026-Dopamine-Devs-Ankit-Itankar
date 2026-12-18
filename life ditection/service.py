"""Lightweight FastAPI adapter for the SUB-SURFACE PC 2 life engine."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field
except ImportError as exc:
    raise SystemExit(
        "FastAPI dependencies are not installed. Install life ditection/requirements.txt."
    ) from exc

import life_ingestion
import life_detection
import noice_reduction
import tdoa_localization


app = FastAPI(title="SUB-SURFACE PC 2 Life Detection Engine", version="0.2.0")


class Sensor(BaseModel):
    sensor_id: str = Field(..., min_length=1)
    x: float
    y: float
    z: float


class GroundTruth(BaseModel):
    x: float
    y: float
    z: float


class AnalyzeRequest(BaseModel):
    mission_id: str = Field(..., min_length=1)
    recording_ref: Optional[str] = None
    channels: Optional[list[list[float]]] = None
    sampling_rate_hz: float = Field(default=1000.0, gt=0)
    propagation_velocity_mps: float = Field(default=1800.0, gt=0)
    sensors: list[Sensor] = Field(default_factory=list)
    ground_truth: Optional[GroundTruth] = None
    synthetic_data: bool = True
    synchronization: Optional[dict] = None
    bandpass_hz: Optional[list[float] | list[list[float]]] = None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _load_channels(request: AnalyzeRequest) -> tuple[np.ndarray, float]:
    if request.channels is not None:
        array = np.asarray(request.channels, dtype=np.float64)
        if array.ndim != 2 or array.shape[0] == 0 or array.shape[1] == 0:
            raise HTTPException(status_code=422, detail="channels must be a non-empty 2D array.")
        if not np.all(np.isfinite(array)):
            raise HTTPException(status_code=422, detail="channels contain NaN or Infinity.")
        return array, float(request.sampling_rate_hz)

    if not request.recording_ref:
        raise HTTPException(
            status_code=422,
            detail="Provide recording_ref or channels.",
        )
    path = Path(request.recording_ref)
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"Recording '{path}' was not found.")
    try:
        ingested = life_ingestion.ingest_signal(
            path,
            sampling_rate_hz=request.sampling_rate_hz,
        )
    except life_ingestion.IngestionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ingested.data, ingested.sampling_rate_hz


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "engine": "life_detection", "version": "0.2.0"}


@app.post("/analyze")
def analyze(request: AnalyzeRequest) -> dict:
    started = time.perf_counter()
    channels, rate = _load_channels(request)

    if channels.shape[1] != len(request.sensors):
        raise HTTPException(
            status_code=422,
            detail=f"Channel count {channels.shape[1]} does not match sensor count {len(request.sensors)}.",
        )
    if not request.sensors:
        raise HTTPException(status_code=422, detail="At least one sensor is required.")

    sensor_coordinates = np.array(
        [[sensor.x, sensor.y, sensor.z] for sensor in request.sensors],
        dtype=np.float64,
    )
    if not np.all(np.isfinite(sensor_coordinates)):
        raise HTTPException(status_code=422, detail="Sensor coordinates must be finite.")

    try:
        bandpass = request.bandpass_hz
        if bandpass is not None and len(bandpass) == 2 and all(
            isinstance(value, (int, float)) for value in bandpass
        ):
            pass
        processed = noice_reduction.process_signals(
            channels,
            rate,
            bandpass_hz=bandpass,
        )
        screening = life_detection.screen_potential_life(
            channels,
            rate,
            processed=processed,
        ).to_dict()
    except (noice_reduction.ProcessingError, life_detection.DetectionError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    localization = None
    try:
        localization = tdoa_localization.localize_tdoa(
            channels,
            sensor_coordinates,
            rate,
            request.propagation_velocity_mps,
            synchronization=request.synchronization,
        )
    except tdoa_localization.LocalizationError as exc:
        localization_warnings = [str(exc)]
        localization_dict = {
            "localization_status": "UNKNOWN",
            "coordinates_m": None,
            "uncertainty_radius_m": None,
            "tdoa_seconds": [],
            "warnings": localization_warnings,
        }
    else:
        localization_dict = localization.to_dict()

    localization_error = None
    coordinates = localization_dict.get("coordinates_m")
    if coordinates is not None and request.ground_truth is not None:
        estimate = np.array(
            [coordinates["x"], coordinates["y"], coordinates["z"]], dtype=np.float64
        )
        truth = np.array(
            [request.ground_truth.x, request.ground_truth.y, request.ground_truth.z],
            dtype=np.float64,
        )
        localization_error = float(np.linalg.norm(estimate - truth))

    status = screening["detection_status"]
    rejected = status == "REJECTED"
    decoy_rejected = rejected
    if "MECHANICAL" in (screening["rejection_reason"] or ""):
        signal_type = "generator_noise"
    elif "FLOODWATER" in (screening["rejection_reason"] or ""):
        signal_type = "floodwater_noise"
    elif "ENVIRONMENTAL" in (screening["rejection_reason"] or ""):
        signal_type = "environmental_vibration"
    else:
        signal_type = "unknown"

    warnings = list(screening["processing_warnings"])
    warnings.extend(localization_dict.get("warnings", []))
    if signal_type == "unknown":
        warnings.append("No calibrated human-life classification is available.")

    return {
        "mission_id": request.mission_id,
        "timestamp": _utc_now(),
        "source_mode": "live",
        "synthetic_data": request.synthetic_data,
        "warnings": warnings,
        "processing_status": "completed",
        "detected": False,
        "coordinates": coordinates,
        "uncertainty_radius_m": localization_dict.get("uncertainty_radius_m"),
        "confidence": None,
        "localization_error_m": localization_error,
        "signal_type": signal_type,
        "decoy_rejected": decoy_rejected,
        "snr_db": None,
        "channel_count": channels.shape[1],
        "processing_metadata": {
            "method": "Module 1-4 PC2 pipeline",
            "bandpass_hz": bandpass,
            "sampling_rate_hz": rate,
            "propagation_velocity_mps": request.propagation_velocity_mps,
            "sensors": [
                {"sensor_id": sensor.sensor_id, "x": sensor.x, "y": sensor.y, "z": sensor.z}
                for sensor in request.sensors
            ],
            "detection": screening,
            "localization": localization_dict,
            "latency_seconds": time.perf_counter() - started,
        },
    }


if __name__ == "__main__":
    try:
        import uvicorn
    except ImportError as exc:
        raise SystemExit("Install life ditection/requirements.txt.") from exc
    uvicorn.run(app, host="0.0.0.0", port=8001)
