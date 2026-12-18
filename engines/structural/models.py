from enum import Enum
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class Classification(str, Enum):
    RED = "RED"
    AMBER = "AMBER"
    GREEN = "GREEN"


class Point3D(BaseModel):
    x: float
    y: float
    z: float


class Defect(BaseModel):
    type: str = Field(min_length=1)
    severity: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"


class RubbleBlock(BaseModel):
    id: str = Field(min_length=1)
    center: Point3D
    dimensions_m: List[float] = Field(min_length=3, max_length=3)
    support_ids: List[str] = Field(default_factory=list)
    defects: List[Defect] = Field(default_factory=list)
    residual_bearing_capacity_kpa: Optional[float] = Field(default=None, ge=0)


class RubbleScene(BaseModel):
    mission_id: str = Field(min_length=1)
    scene_id: str = Field(min_length=1)
    blocks: List[RubbleBlock] = Field(default_factory=list)


class BlockAnalysis(BaseModel):
    block_id: str
    classification: Classification
    displacement_m: Optional[float] = None
    residual_bearing_capacity_kpa: Optional[float] = None
    reason: str


class StructuralAnalysisRequest(BaseModel):
    scene: RubbleScene
    simulated_displacements_m: Dict[str, float] = Field(default_factory=dict)


class StructuralAnalysisResponse(BaseModel):
    mission_id: str
    scene_id: str
    status: Literal["ANALYSIS_COMPLETE", "INCOMPLETE"]
    blocks: List[BlockAnalysis]
    keystone_ids: List[str]
    caveats: List[str]


class ShoringConfiguration(BaseModel):
    block_id: str
    configuration_id: str
    positions: List[Point3D] = Field(default_factory=list)
    factor_of_safety: Optional[float] = Field(default=None, ge=0)
    bearing_capacity_kpa: Optional[float] = Field(default=None, ge=0)


class ShoringRequest(BaseModel):
    mission_id: str = Field(min_length=1)
    scene_id: str = Field(min_length=1)
    configurations: List[ShoringConfiguration]


class ShoringResponse(BaseModel):
    mission_id: str
    scene_id: str
    status: Literal["EVALUATED", "INCOMPLETE"]
    configurations: List[ShoringConfiguration]
    recommended_configuration_id: Optional[str] = None
    caveats: List[str]
