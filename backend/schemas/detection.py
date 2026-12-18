"""Pydantic schemas for Life Detection Engine (PC 1 <-> PC 2)."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from backend.schemas.common import DataSource, MissionStageName, Point3D, ResponseEnvelope


class SurveyStatus(str, Enum):
    """Allowed Stage 3 zone sensor survey statuses."""

    POTENTIAL_DETECTION = "POTENTIAL_DETECTION"
    NO_DETECTION = "NO_DETECTION"
    UNKNOWN = "UNKNOWN"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class SignalType(str, Enum):
    """Required life-detection signal categories."""

    POTENTIAL_HUMAN_ACTIVITY = "potential_human_activity"
    GENERATOR_NOISE = "generator_noise"
    FLOODWATER_NOISE = "floodwater_noise"
    ENVIRONMENTAL_VIBRATION = "environmental_vibration"
    UNKNOWN = "unknown"


class SensorPosition(BaseModel):
    """3D coordinate of an individual acoustic/seismic/piezo sensor."""

    sensor_id: str = Field(..., min_length=1, max_length=32)
    x: float
    y: float
    z: float


class DetectionAnalyzeRequest(BaseModel):
    """Request payload for POST /api/detection/analyze."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    zone_id: Optional[str] = Field(
        default=None,
        max_length=32,
        description="Optional Stage 1 zone identifier under survey",
    )
    recording_ref: Optional[str] = Field(
        default=None,
        description="Reference to uploaded CSV/WAV path or synthetic preset ('preset:tdoa_impulse', etc.)",
    )
    artifact_id: Optional[int] = Field(
        default=None,
        description="Optional uploaded SQLite artifact ID for persisted signal recordings",
    )
    channels: Optional[list[list[float]]] = Field(
        default=None,
        description="Optional raw 2D waveform array (samples x channels)",
    )
    sampling_rate_hz: float = Field(default=1000.0, gt=0)
    propagation_velocity_mps: float = Field(default=1800.0, gt=0)
    sensors: list[SensorPosition] = Field(
        default_factory=list,
        description="Multi-channel sensor coordinates in metres",
    )
    ground_truth: Optional[Point3D] = Field(
        default=None,
        description="Optional known source coordinates for evaluation",
    )
    bandpass_hz: Optional[list[float]] = None
    synchronization: Optional[dict[str, Any]] = None
    data_source: DataSource = "simulated"
    synthetic_data: bool = True


class DetectionResultResponse(ResponseEnvelope):
    """Standardized Stage 3 & Stage 4 Life Detection Engine output."""

    zone_id: Optional[str] = None
    survey_status: SurveyStatus = SurveyStatus.UNKNOWN
    zone_clearance: Literal["NOT_CLEARED"] = "NOT_CLEARED"
    detected: bool
    coordinates: Optional[Point3D] = None
    uncertainty_radius_m: Optional[float] = Field(default=None, ge=0)
    uncertainty_ellipsoid_m: Optional[Point3D] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    localization_error_m: Optional[float] = Field(default=None, ge=0)
    signal_type: SignalType
    decoy_rejected: bool
    snr_db: Optional[float] = None
    channel_count: int = Field(default=0, ge=0)
    processing_metadata: dict[str, Any] = Field(default_factory=dict)
