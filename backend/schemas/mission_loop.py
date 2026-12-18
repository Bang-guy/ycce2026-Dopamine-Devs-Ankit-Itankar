"""Pydantic schemas for the 8-stage mission loop (stage log, Stage 1 triage, Stage 8 outcomes)."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from backend.schemas.common import DataSource, MissionStageName, Point3D, ResponseEnvelope, utc_now


class StageLogEntry(BaseModel):
    """Individual appended execution entry in a mission's 8-stage record."""

    id: int
    mission_id: str
    stage: MissionStageName
    timestamp: datetime
    status: str
    units: dict[str, str] = Field(default_factory=dict)
    confidence_or_uncertainty: dict[str, Any] = Field(default_factory=dict)
    data_source: DataSource = "simulated"
    summary: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)


class MissionStageOverviewResponse(BaseModel):
    """Unified 8-stage mission timeline & status summary."""

    mission_id: str
    completed_stages: list[MissionStageName] = Field(default_factory=list)
    latest_stage: Optional[MissionStageName] = None
    stages: list[StageLogEntry] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Stage 1 — Macro Triage (prioritization heuristic only, never life detection)
# ---------------------------------------------------------------------------


class ZoneInput(BaseModel):
    """Zone descriptor extracted from site map, building info, or responder annotation."""

    zone_id: str = Field(..., min_length=1, max_length=32)
    label: str = Field(..., min_length=1, max_length=120)
    features: list[str] = Field(
        default_factory=list,
        description="Structural tags e.g. 'void', 'lean_to_slab', 'stairwell', 'building_core', 'pancake_collapse', 'basement'",
    )
    floors_above: int = Field(default=1, ge=0, le=50)
    accessibility: str = Field(default="moderate", pattern=r"^(easy|moderate|difficult|blocked)$")
    row: int = Field(default=0, ge=0, le=20)
    col: int = Field(default=0, ge=0, le=20)


class TriageAnalyzeRequest(BaseModel):
    """Request payload for Stage 1 rule-based macro triage."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    artifact_id: Optional[int] = Field(
        default=None,
        description="Optional uploaded site map or drone image artifact ID",
    )
    building_info: dict[str, Any] = Field(default_factory=dict)
    zones: list[ZoneInput] = Field(default_factory=list)
    data_source: DataSource = "simulated"


class ZonePriority(BaseModel):
    """Rule-based burial-zone heuristic score (NOT a life detection claim)."""

    zone_id: str
    label: str
    priority_score: float = Field(..., ge=0.0, le=100.0)
    priority_tier: str = Field(..., pattern=r"^(HIGH|MEDIUM|LOW)$")
    reasons: list[str] = Field(default_factory=list)
    row: int = 0
    col: int = 0


class TriageAnalyzeResponse(ResponseEnvelope):
    """Stage 1 output containing ranked burial-zone priority heatmap."""

    artifact_id: Optional[int] = None
    artifact_filename: Optional[str] = None
    heuristic_notice: str = (
        "Prioritization heuristic only (voids/stairwells/lean-to slabs); NOT a life detector — never present as 'people are here'."
    )
    zones: list[ZonePriority] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Stage 8 — Outcome Feedback & Evaluation Metrics (SIMULATED at hackathon)
# ---------------------------------------------------------------------------


class OutcomeCategory(str, Enum):
    """Recorded field outcome per detection or missed-victim find."""

    PERSON_FOUND = "PERSON_FOUND"
    NOBODY_THERE = "NOBODY_THERE"
    MISSED_PERSON_FOUND = "MISSED_PERSON_FOUND"


class OutcomeCreateRequest(BaseModel):
    """Input payload for POST /api/outcomes/{mission_id}."""

    zone_id: Optional[str] = Field(default=None, max_length=32)
    detection_detected: bool = Field(
        default=True,
        description="Whether PC 2 flagged a potential detection for this zone/point",
    )
    estimated_coordinates: Optional[Point3D] = None
    actual_coordinates: Optional[Point3D] = None
    distance_error_m: Optional[float] = Field(default=None, ge=0.0)
    outcome_category: OutcomeCategory
    people_found_count: int = Field(default=0, ge=0, le=50)
    notes: str = Field(default="", max_length=500)
    data_source: DataSource = "simulated"


class OutcomeEntryResponse(BaseModel):
    """Persisted Stage 8 outcome record."""

    id: int
    mission_id: str
    zone_id: Optional[str] = None
    detection_detected: bool
    estimated_coordinates: Optional[Point3D] = None
    actual_coordinates: Optional[Point3D] = None
    distance_error_m: Optional[float] = None
    outcome_category: OutcomeCategory
    people_found_count: int
    notes: str = ""
    data_source: DataSource = "simulated"
    simulated_label: str = "SIMULATED HACKATHON OUTCOME DATA"
    created_at: datetime = Field(default_factory=utc_now)


class OutcomeMetrics(BaseModel):
    """Computed Stage 8 operational accuracy & localization metrics."""

    people_rescued: int = 0
    correct_detections: int = 0
    wrong_detections: int = 0
    false_alarms: int = 0
    missed_detections: int = 0
    precision: Optional[float] = None
    recall: Optional[float] = None
    mean_localization_error_m: Optional[float] = None


class OutcomeSummaryResponse(ResponseEnvelope):
    """Aggregated Stage 8 outcomes + computed evaluation metrics."""

    simulated_notice: str = (
        "SIMULATED DATA — Recorded at hackathon for evaluation; NOT real-world rescue validation."
    )
    entries: list[OutcomeEntryResponse] = Field(default_factory=list)
    metrics: OutcomeMetrics = Field(default_factory=OutcomeMetrics)
