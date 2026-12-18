from enum import Enum
from math import isfinite
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class Classification(str, Enum):
    RED = "RED"
    AMBER = "AMBER"
    GREEN = "GREEN"


class Point3D(BaseModel):
    x: float = Field(allow_inf_nan=False)
    y: float = Field(allow_inf_nan=False)
    z: float = Field(allow_inf_nan=False)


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

    @field_validator("dimensions_m")
    @classmethod
    def dimensions_must_be_positive_and_finite(cls, dimensions: List[float]) -> List[float]:
        if any(not isfinite(dimension) or dimension <= 0 for dimension in dimensions):
            raise ValueError("block dimensions must be finite values greater than zero")
        return dimensions


class RubbleScene(BaseModel):
    mission_id: str = Field(min_length=1)
    scene_id: str = Field(min_length=1)
    blocks: List[RubbleBlock] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_block_references(self) -> "RubbleScene":
        block_ids = [block.id for block in self.blocks]
        if len(block_ids) != len(set(block_ids)):
            raise ValueError("block IDs must be unique within a scene")

        known_ids = set(block_ids)
        for block in self.blocks:
            unknown_supports = set(block.support_ids) - known_ids - {"ground"}
            if unknown_supports:
                raise ValueError(
                    f"block {block.id!r} references unknown supports: "
                    f"{', '.join(sorted(unknown_supports))}"
                )
            if block.id in block.support_ids:
                raise ValueError(f"block {block.id!r} cannot support itself")
        return self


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
