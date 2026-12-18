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

    @field_validator("id")
    @classmethod
    def id_must_not_use_ground_reserved_name(cls, block_id: str) -> str:
        if block_id == "ground":
            raise ValueError("'ground' is reserved for the fixed support node")
        return block_id

    @field_validator("dimensions_m")
    @classmethod
    def dimensions_must_be_positive_and_finite(cls, dimensions: List[float]) -> List[float]:
        if any(not isfinite(dimension) or dimension <= 0 for dimension in dimensions):
            raise ValueError("block dimensions must be finite values greater than zero")
        return dimensions

    @field_validator("support_ids")
    @classmethod
    def support_ids_must_be_unique(cls, support_ids: List[str]) -> List[str]:
        if len(support_ids) != len(set(support_ids)):
            raise ValueError("support IDs must be unique for each block")
        return support_ids


class EntryHole(BaseModel):
    hole_id: str = Field(min_length=1)
    position: Point3D
    clearance_m: float = Field(gt=0, allow_inf_nan=False)


class RubbleScene(BaseModel):
    mission_id: str = Field(min_length=1)
    scene_id: str = Field(min_length=1)
    blocks: List[RubbleBlock] = Field(min_length=1)
    entry_holes: List[EntryHole] = Field(default_factory=list)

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


class BlockRemovalAnalysisRequest(BaseModel):
    scene: RubbleScene
    density_kg_m3: float = Field(gt=0, allow_inf_nan=False)
    contact_stiffness_n_m: float = Field(gt=0, allow_inf_nan=False)
    gravity_m_s2: float = Field(gt=0, allow_inf_nan=False)
    applied_loads_n: Dict[str, float] = Field(default_factory=dict)

    @field_validator("applied_loads_n")
    @classmethod
    def applied_loads_must_be_finite_and_downward(
        cls, loads: Dict[str, float]
    ) -> Dict[str, float]:
        if any(not isfinite(load) or load < 0 for load in loads.values()):
            raise ValueError("additional loads must be finite and non-negative")
        return loads

    @model_validator(mode="after")
    def load_ids_must_exist(self) -> "BlockRemovalAnalysisRequest":
        block_ids = {block.id for block in self.scene.blocks}
        unknown_ids = set(self.applied_loads_n) - block_ids
        if unknown_ids:
            raise ValueError(
                f"additional loads reference unknown blocks: {', '.join(sorted(unknown_ids))}"
            )
        return self


class BlockRemovalOutcome(BaseModel):
    removed_block_id: str
    status: Literal["SOLVED", "NO_LOAD_PATH", "NO_REMAINING_BLOCKS"]
    disconnected_block_ids: List[str] = Field(default_factory=list)
    post_removal_displacements_m: Dict[str, float] = Field(default_factory=dict)
    max_displacement_change_m: Optional[float] = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    most_affected_block_id: Optional[str] = None
    is_keystone: Optional[bool] = None


class BlockRemovalAnalysisResponse(BaseModel):
    mission_id: str
    scene_id: str
    analysis_model: Literal["1D_VERTICAL_SPRING_NETWORK_SURROGATE"]
    density_kg_m3: float
    contact_stiffness_n_m: float
    gravity_m_s2: float
    applied_loads_n: Dict[str, float]
    baseline_displacements_m: Dict[str, float]
    removals: List[BlockRemovalOutcome]
    caveats: List[str]


class ShoringConfiguration(BaseModel):
    block_id: str
    configuration_id: str
    positions: List[Point3D] = Field(default_factory=list)
    factor_of_safety: Optional[float] = Field(default=None, ge=0)
    bearing_capacity_kpa: Optional[float] = Field(default=None, ge=0)
    capacity_kn: Optional[float] = Field(default=None, gt=0)


class ShoringRequest(BaseModel):
    mission_id: str = Field(min_length=1)
    scene_id: str = Field(min_length=1)
    load_kg: float = Field(default=200.0, gt=0, allow_inf_nan=False)
    scene: Optional[RubbleScene] = None
    configurations: List[ShoringConfiguration] = Field(default_factory=list)


class ShoringResponse(BaseModel):
    mission_id: str
    scene_id: str
    status: Literal["EVALUATED", "INCOMPLETE"]
    configurations: List[ShoringConfiguration]
    recommended_configuration_id: Optional[str] = None
    computed_factor_of_safety: Optional[float] = None
    load_kg: float = 200.0
    meets_target_fos: bool = False
    caveats: List[str]


class RemovalStepOutcome(BaseModel):
    step: int
    removed_block_id: str
    status: Literal["STABLE", "KEYSTONE_EXCEEDED", "NO_LOAD_PATH", "NO_REMAINING_BLOCKS"]
    max_displacement_change_m: Optional[float] = None
    fos_before_step: Optional[float] = None
    fos_after_step: Optional[float] = None
    stable: bool
    disconnected_block_ids: List[str] = Field(default_factory=list)
    notes: str = ""


class SequentialRemovalRequest(BaseModel):
    scene: RubbleScene
    density_kg_m3: float = Field(default=2400.0, gt=0, allow_inf_nan=False)
    contact_stiffness_n_m: float = Field(default=1_000_000.0, gt=0, allow_inf_nan=False)
    gravity_m_s2: float = Field(default=9.81, gt=0, allow_inf_nan=False)
    load_kg: float = Field(default=200.0, gt=0, allow_inf_nan=False)
    prop_capacity_kn: float = Field(default=60.0, gt=0, allow_inf_nan=False)
    candidate_block_ids: Optional[List[str]] = None


class SequentialRemovalResponse(BaseModel):
    mission_id: str
    scene_id: str
    fos_before: Optional[float] = None
    fos_after: Optional[float] = None
    recommended_removal_order: List[str] = Field(default_factory=list)
    steps: List[RemovalStepOutcome] = Field(default_factory=list)
    caveats: List[str] = Field(default_factory=list)
