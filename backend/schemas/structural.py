"""Pydantic schemas for Structural Intelligence Engine (PC 1 <-> PC 3)."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from backend.schemas.common import Dimensions3D, Point3D, ResponseEnvelope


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
    """Request payload for POST /api/structure/analyze."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    scene_ref: Optional[str] = Field(
        default=None,
        description="Reference to uploaded rubble scene geometry or scenario ID",
    )
    artifact_id: Optional[int] = Field(
        default=None,
        description="Optional uploaded SQLite artifact ID for custom JSON rubble scenes",
    )
    density_kg_m3: float = Field(default=2400.0, gt=0)
    contact_stiffness_n_m: float = Field(default=1_000_000.0, gt=0)
    gravity_m_s2: float = Field(default=9.81, gt=0)
    incomplete_geometry: bool = False
    synthetic_data: bool = True


class StructureAnalysisResponse(ResponseEnvelope):
    """Standardized Structural Intelligence Engine analysis output."""

    incomplete_geometry: bool = False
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


class ShoringResponse(ResponseEnvelope):
    """Standardized shoring and Factor of Safety verification output."""

    recommended: bool
    locations: list[ShoringLocation] = Field(default_factory=list)
    factor_of_safety: float = Field(..., ge=0)
    load_kg: float = Field(..., gt=0)
    meets_target_fos: bool
    calculation_method: str
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
