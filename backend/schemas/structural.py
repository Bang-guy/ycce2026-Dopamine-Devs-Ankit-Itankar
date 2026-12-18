"""Pydantic schemas for Structural Intelligence Engine (PC 1 <-> PC 3)."""

from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field

from backend.schemas.common import (
    DataSource,
    Dimensions3D,
    MissionStageName,
    Point3D,
    ResponseEnvelope,
)


class BlockClassification(str, Enum):
    """Hackathon structural classification tiers."""

    RED = "RED"
    AMBER = "AMBER"
    GREEN = "GREEN"


class DefectInfo(BaseModel):
    """Detected or annotated concrete defect on a block."""

    type: str = Field(..., min_length=1, max_length=64)
    severity: str = Field(..., pattern=r"^(low|medium|high|critical)$")
    confidence: float = Field(..., ge=0.0, le=1.0)


class RubbleBlock(BaseModel):
    """Structural state of an individual concrete rubble block."""

    block_id: str = Field(..., min_length=1, max_length=64)
    center: Point3D
    dimensions: Dimensions3D
    classification: BlockClassification
    displacement_cm: Optional[float] = Field(default=None, ge=0)
    keystone: bool = False
    residual_bearing_capacity_kpa: Optional[float] = Field(default=None, ge=0)
    defects: list[DefectInfo] = Field(default_factory=list)
    notes: str = ""


class EntryHole(BaseModel):
    """Candidate access opening into the collapsed void."""

    hole_id: str = Field(..., min_length=1, max_length=64)
    position: Point3D
    clearance_m: float = Field(..., gt=0)


class StructureAnalyzeRequest(BaseModel):
    """Request payload for POST /api/structure/analyze (Stage 2 or Stage 5)."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    stage: MissionStageName = MissionStageName.STAGE_2_PRECHECK
    zone_id: Optional[str] = Field(default=None, max_length=32)
    scene_ref: Optional[str] = Field(
        default=None,
        description="Reference to uploaded rubble scene geometry or scenario ID",
    )
    artifact_id: Optional[int] = Field(
        default=None,
        description="Optional uploaded SQLite artifact ID for custom JSON rubble scenes",
    )
    victim_target: Optional[Point3D] = Field(
        default=None,
        description="Stage 5 localized target coordinates (triggers target-overhead keystone re-analysis)",
    )
    target_radius_m: float = Field(default=2.5, gt=0.0, le=20.0)
    load_kg: float = Field(default=200.0, gt=0.0)
    density_kg_m3: float = Field(default=2400.0, gt=0)
    contact_stiffness_n_m: float = Field(default=1_000_000.0, gt=0)
    gravity_m_s2: float = Field(default=9.81, gt=0)
    incomplete_geometry: bool = False
    data_source: DataSource = "simulated"
    synthetic_data: bool = True


class StructureAnalysisResponse(ResponseEnvelope):
    """Standardized Structural Intelligence Engine analysis output."""

    zone_id: Optional[str] = None
    scene_ref: Optional[str] = None
    artifact_id: Optional[int] = None
    incomplete_geometry: bool = False
    safe_sensor_zones: list[str] = Field(default_factory=list)
    victim_target: Optional[Point3D] = None
    reclassified_keystones: list[str] = Field(default_factory=list)
    blocks: list[RubbleBlock] = Field(default_factory=list)
    entry_holes: list[EntryHole] = Field(default_factory=list)
    calculation_method: str
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class ShoringLocation(BaseModel):
    """Proposed or recommended shoring prop placement."""

    shoring_id: str = Field(..., min_length=1, max_length=64)
    position: Point3D
    capacity_kn: float = Field(..., gt=0)


class ShoringRequest(BaseModel):
    """Request payload for POST /api/structure/shoring."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    load_kg: float = Field(default=200.0, gt=0)
    proposed_locations: list[ShoringLocation] = Field(default_factory=list)
    data_source: DataSource = "simulated"


class ShoringResponse(ResponseEnvelope):
    """Standardized shoring and Factor of Safety verification output."""

    recommended: bool
    locations: list[ShoringLocation] = Field(default_factory=list)
    fos_before: Optional[float] = Field(default=None, ge=0)
    fos_after: Optional[float] = Field(default=None, ge=0)
    factor_of_safety: float = Field(..., ge=0)
    load_kg: float = Field(..., gt=0)
    meets_target_fos: bool
    calculation_method: str
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class RemovalStepResult(BaseModel):
    """Single step in Stage 6 block removal order with per-step stability re-check."""

    step: int
    removed_block_id: str
    status: Literal["STABLE", "KEYSTONE_EXCEEDED", "NO_LOAD_PATH", "NO_REMAINING_BLOCKS"]
    max_displacement_after_cm: Optional[float] = None
    fos_before_step: Optional[float] = None
    fos_after_step: Optional[float] = None
    stable: bool
    disconnected_block_ids: list[str] = Field(default_factory=list)
    notes: str = ""


class RemovalPlanRequest(BaseModel):
    """Request payload for POST /api/structure/removal-plan (Stage 6)."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    scene_ref: Optional[str] = None
    artifact_id: Optional[int] = None
    prop_capacity_kn: float = Field(default=60.0, gt=0)
    load_kg: float = Field(default=200.0, gt=0)
    density_kg_m3: float = Field(default=2400.0, gt=0)
    contact_stiffness_n_m: float = Field(default=1_000_000.0, gt=0)
    gravity_m_s2: float = Field(default=9.81, gt=0)
    candidate_block_ids: Optional[list[str]] = None
    data_source: DataSource = "simulated"


class RemovalPlanResponse(ResponseEnvelope):
    """Computed Stage 6 removal order with stability re-check after each block removal."""

    fos_before: Optional[float] = None
    fos_after: Optional[float] = None
    load_kg: float = 200.0
    recommended_removal_order: list[str] = Field(default_factory=list)
    steps: list[RemovalStepResult] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
