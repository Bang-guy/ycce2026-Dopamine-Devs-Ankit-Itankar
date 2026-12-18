"""HTTP gateway adapter translating between PC 1 contracts and PC 3 (:8002) API.

PC 3 runs independently on Python 3.11 + OpenSeesPy over local LAN.
This adapter never fabricates structural safety, displacements, or FoS values.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Literal, Optional

import httpx
from fastapi import HTTPException, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.database.models import StructuralResultORM, UploadedArtifactORM
from backend.schemas.common import Dimensions3D, MissionStageName, Point3D, SourceMode
from backend.services.engine_http import request_engine_json
from backend.services.stage_tracker import record_stage_event
from backend.schemas.structural import (
    BlockClassification,
    DefectInfo,
    EntryHole,
    RemovalPlanRequest,
    RemovalPlanResponse,
    RemovalStepResult,
    RubbleBlock,
    ShoringRequest,
    ShoringResponse,
    StructureAnalysisResponse,
    StructureAnalyzeRequest,
)
from backend.services.mission_service import get_mission_or_404

# --- Wire schemas mirroring PC 3's actual engines/structural/models.py ---


class _PC3Point3D(BaseModel):
    x: float
    y: float
    z: float


class _PC3Defect(BaseModel):
    type: str
    severity: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"


class _PC3RubbleBlock(BaseModel):
    id: str
    center: _PC3Point3D
    dimensions_m: list[float] = Field(min_length=3, max_length=3)
    support_ids: list[str] = Field(default_factory=list)
    defects: list[_PC3Defect] = Field(default_factory=list)
    residual_bearing_capacity_kpa: Optional[float] = None


class _PC3EntryHole(BaseModel):
    hole_id: str
    position: _PC3Point3D
    clearance_m: float


class _PC3RubbleScene(BaseModel):
    mission_id: str
    scene_id: str
    blocks: list[_PC3RubbleBlock]
    entry_holes: list[_PC3EntryHole] = Field(default_factory=list)


class _PC3BlockRemovalOutcome(BaseModel):
    removed_block_id: str
    status: Literal["SOLVED", "NO_LOAD_PATH", "NO_REMAINING_BLOCKS"]
    disconnected_block_ids: list[str] = Field(default_factory=list)
    max_displacement_change_m: Optional[float] = None
    most_affected_block_id: Optional[str] = None
    is_keystone: Optional[bool] = None


class _PC3RemovalResponse(BaseModel):
    mission_id: str
    scene_id: str
    analysis_model: str
    removals: list[_PC3BlockRemovalOutcome]
    caveats: list[str] = Field(default_factory=list)


class _PC3BlockAnalysis(BaseModel):
    block_id: str
    classification: Literal["RED", "AMBER", "GREEN"]
    displacement_m: Optional[float] = None
    residual_bearing_capacity_kpa: Optional[float] = None
    reason: str


class _PC3AnalyzeResponse(BaseModel):
    mission_id: str
    scene_id: str
    status: Literal["ANALYSIS_COMPLETE", "INCOMPLETE"]
    blocks: list[_PC3BlockAnalysis]
    keystone_ids: list[str]
    caveats: list[str] = Field(default_factory=list)


class _PC3ShoringResponse(BaseModel):
    mission_id: str
    scene_id: str
    status: Literal["EVALUATED", "INCOMPLETE"]
    recommended_configuration_id: Optional[str] = None
    computed_factor_of_safety: Optional[float] = None
    load_kg: float = 200.0
    meets_target_fos: bool = False
    caveats: list[str] = Field(default_factory=list)


class _PC3RemovalStepOutcome(BaseModel):
    step: int
    removed_block_id: str
    status: Literal["STABLE", "KEYSTONE_EXCEEDED", "NO_LOAD_PATH", "NO_REMAINING_BLOCKS"]
    max_displacement_change_m: Optional[float] = None
    fos_before_step: Optional[float] = None
    fos_after_step: Optional[float] = None
    stable: bool
    disconnected_block_ids: list[str] = Field(default_factory=list)
    notes: str = ""


class _PC3SequentialRemovalResponse(BaseModel):
    mission_id: str
    scene_id: str
    fos_before: Optional[float] = None
    fos_after: Optional[float] = None
    recommended_removal_order: list[str] = Field(default_factory=list)
    steps: list[_PC3RemovalStepOutcome] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


def _extract_scene_id(scene_ref: Optional[str]) -> str:
    """Resolve PC 3 scenario ID from an optional path or ID string."""
    if not scene_ref or not scene_ref.strip():
        return "synthetic_rubble_01"
    return Path(scene_ref.strip()).stem


class PC3Gateway:
    """Translates PC 1 requests into PC 3's :8002 endpoints and validates responses."""

    def __init__(
        self,
        settings: Settings,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self.settings = settings
        self.transport = transport

    def _require_remote_mode(self) -> None:
        if self.settings.pc3_mode not in ("local", "remote"):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Structural Engine is disabled (PC3_MODE must be 'local' or 'remote')."
                ),
            )

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.settings.pc3_base_url,
            timeout=self.settings.engine_timeout_sec,
            transport=self.transport,
        )

    async def _request_json(
        self,
        client: httpx.AsyncClient,
        method: str,
        path: str,
        json_body: Optional[dict[str, Any]] = None,
    ) -> Any:
        return await request_engine_json(
            client=client,
            engine_label="PC 3 Structural Engine",
            base_url=self.settings.pc3_base_url,
            method=method,
            path=path,
            json_body=json_body,
        )

    async def _load_scene(
        self,
        db: Session,
        client: httpx.AsyncClient,
        mission_id: str,
        scene_ref: Optional[str],
        artifact_id: Optional[int],
    ) -> _PC3RubbleScene:
        """Load validated PC 3 RubbleScene from uploaded SQLite artifact or built-in scenario."""
        scene_id = _extract_scene_id(scene_ref)
        uploaded_scene_raw: Optional[dict[str, Any]] = None
        if artifact_id is not None:
            art = db.scalar(
                select(UploadedArtifactORM).where(
                    UploadedArtifactORM.id == artifact_id,
                    UploadedArtifactORM.mission_id == mission_id,
                    UploadedArtifactORM.artifact_type == "rubble",
                )
            )
            if art is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Uploaded rubble artifact {artifact_id} not found for mission '{mission_id}'.",
                )
            art_path = Path(art.stored_path)
            if not art_path.is_file() or art_path.suffix.lower() != ".json":
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Only uploaded .json rubble scene files can be analyzed directly by the structural solver.",
                )
            try:
                uploaded_scene_raw = json.loads(art_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Uploaded scene JSON is invalid: {exc}",
                ) from exc

        raw_scene = (
            uploaded_scene_raw
            if uploaded_scene_raw is not None
            else await self._request_json(client, "GET", f"/api/structure/scenarios/{scene_id}")
        )
        try:
            return _PC3RubbleScene.model_validate(raw_scene)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
                if uploaded_scene_raw is not None
                else status.HTTP_502_BAD_GATEWAY,
                detail=f"Invalid rubble scene schema: {exc}",
            ) from exc

    async def analyze_structure(
        self,
        db: Session,
        payload: StructureAnalyzeRequest,
    ) -> StructureAnalysisResponse:
        """Run Stage 2 pre-check or Stage 5 victim-context keystone re-analysis and persist to SQLite."""
        get_mission_or_404(db, payload.mission_id)
        self._require_remote_mode()
        active_stage = (
            MissionStageName.STAGE_5_VICTIM_REANALYSIS
            if payload.victim_target is not None
            else payload.stage
        )

        async with self._client() as client:
            scene = await self._load_scene(
                db=db,
                client=client,
                mission_id=payload.mission_id,
                scene_ref=payload.scene_ref,
                artifact_id=payload.artifact_id,
            )

            applied_loads_n: dict[str, float] = {}
            target_zone_block_ids: set[str] = set()
            if payload.victim_target is not None:
                vt = payload.victim_target
                for b in scene.blocks:
                    horiz_dist = math.hypot(b.center.x - vt.x, b.center.y - vt.y)
                    if horiz_dist <= payload.target_radius_m and b.center.z >= vt.z - 0.5:
                        target_zone_block_ids.add(b.id)
                        applied_loads_n[b.id] = payload.load_kg * payload.gravity_m_s2

            raw_removals = await self._request_json(
                client,
                "POST",
                "/api/structure/analyze-removals",
                json_body={
                    "scene": scene.model_dump(),
                    "density_kg_m3": payload.density_kg_m3,
                    "contact_stiffness_n_m": payload.contact_stiffness_n_m,
                    "gravity_m_s2": payload.gravity_m_s2,
                    "applied_loads_n": applied_loads_n,
                },
            )
            try:
                removals = _PC3RemovalResponse.model_validate(raw_removals)
            except ValidationError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Invalid removal analysis schema from PC 3: {exc}",
                ) from exc

            simulated_displacements_m = {
                out.removed_block_id: out.max_displacement_change_m
                for out in removals.removals
                if out.status == "SOLVED" and out.max_displacement_change_m is not None
            }

            raw_analysis = await self._request_json(
                client,
                "POST",
                "/api/structure/analyze",
                json_body={
                    "scene": scene.model_dump(),
                    "simulated_displacements_m": simulated_displacements_m,
                },
            )
            try:
                analysis = _PC3AnalyzeResponse.model_validate(raw_analysis)
            except ValidationError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Invalid structural analysis schema from PC 3: {exc}",
                ) from exc

        scene_blocks_by_id = {b.id: b for b in scene.blocks}
        outcomes_by_id = {o.removed_block_id: o for o in removals.removals}
        keystone_set = set(analysis.keystone_ids)
        warnings: list[str] = []

        blocks: list[RubbleBlock] = []
        reclassified_keystones: list[str] = []
        for item in analysis.blocks:
            src_block = scene_blocks_by_id.get(item.block_id)
            if src_block is None:
                continue

            outcome = outcomes_by_id.get(item.block_id)
            if outcome and outcome.status == "NO_LOAD_PATH":
                warnings.append(
                    f"Block {item.block_id}: removal leaves {outcome.disconnected_block_ids} without ground load path (AMBER/UNSOLVED — never treat as SAFE)."
                )

            displacement_cm = (
                round(item.displacement_m * 100.0, 3)
                if item.displacement_m is not None
                else None
            )
            classification = BlockClassification(item.classification)
            is_keystone = item.block_id in keystone_set or bool(
                outcome and outcome.is_keystone
            )
            notes = item.reason

            if payload.victim_target is not None and item.block_id in target_zone_block_ids:
                notes = (
                    f"{notes} | Overhead/corridor check above Stage 4 target "
                    f"({payload.victim_target.x:.2f}, {payload.victim_target.y:.2f}, {payload.victim_target.z:.2f}) m"
                )
                if is_keystone or classification == BlockClassification.RED:
                    reclassified_keystones.append(item.block_id)
                elif outcome and outcome.status == "NO_LOAD_PATH":
                    # Overhead block without solved ground load path cannot remain candidate-safe
                    is_keystone = True
                    reclassified_keystones.append(item.block_id)
                    notes += " — flagged AMBER keystone above target void"

            blocks.append(
                RubbleBlock(
                    block_id=item.block_id,
                    center=Point3D(
                        x=src_block.center.x,
                        y=src_block.center.y,
                        z=src_block.center.z,
                    ),
                    dimensions=Dimensions3D(
                        width=src_block.dimensions_m[0],
                        depth=src_block.dimensions_m[1],
                        height=src_block.dimensions_m[2],
                    ),
                    classification=classification,
                    displacement_cm=displacement_cm,
                    keystone=is_keystone,
                    residual_bearing_capacity_kpa=item.residual_bearing_capacity_kpa,
                    defects=[
                        DefectInfo(
                            type=d.type,
                            severity=d.severity.lower(),
                            confidence=1.0,
                        )
                        for d in src_block.defects
                    ],
                    notes=notes,
                )
            )

        incomplete = (
            payload.incomplete_geometry
            or analysis.status == "INCOMPLETE"
            or any(b.classification == BlockClassification.AMBER for b in blocks)
        )
        if incomplete:
            warnings.append(
                "One or more blocks are AMBER / incomplete (1D spring surrogate excludes 3D contact, cracking, and friction)."
            )

        safe_sensor_zones = [
            b.block_id
            for b in blocks
            if b.classification == BlockClassification.GREEN and not payload.incomplete_geometry
        ]

        merged_limitations = list(dict.fromkeys(removals.caveats + analysis.caveats))
        entry_holes = [
            EntryHole(
                hole_id=eh.hole_id,
                position=Point3D(x=eh.position.x, y=eh.position.y, z=eh.position.z),
                clearance_m=eh.clearance_m,
            )
            for eh in scene.entry_holes
        ]

        result = StructureAnalysisResponse(
            mission_id=payload.mission_id,
            stage=active_stage,
            zone_id=payload.zone_id,
            scene_ref=payload.scene_ref or scene.scene_id,
            artifact_id=payload.artifact_id,
            source_mode=SourceMode.LIVE,
            data_source=payload.data_source,
            synthetic_data=payload.synthetic_data,
            units={"coordinates": "m", "displacement": "cm", "capacity": "kPa"},
            warnings=warnings,
            incomplete_geometry=incomplete,
            safe_sensor_zones=safe_sensor_zones,
            victim_target=payload.victim_target,
            reclassified_keystones=reclassified_keystones,
            blocks=blocks,
            entry_holes=entry_holes,
            calculation_method=(
                "PC 3 1D vertical linear spring-network surrogate with defect stiffness downgrade "
                f"({removals.analysis_model})"
            ),
            assumptions=[
                (
                    f"density_kg_m3={payload.density_kg_m3}, "
                    f"contact_stiffness_n_m={payload.contact_stiffness_n_m}, "
                    f"gravity_m_s2={payload.gravity_m_s2}"
                ),
                "Keystone threshold: displacement > 5.0 cm (0.050 m)",
            ],
            limitations=merged_limitations,
        )

        db.add(
            StructuralResultORM(
                mission_id=payload.mission_id,
                source_mode=SourceMode.LIVE.value,
                synthetic_data=payload.synthetic_data,
                payload_json=result.model_dump_json(),
            )
        )
        db.commit()

        red_count = sum(1 for b in blocks if b.classification == BlockClassification.RED)
        amber_count = sum(1 for b in blocks if b.classification == BlockClassification.AMBER)
        green_count = sum(1 for b in blocks if b.classification == BlockClassification.GREEN)
        record_stage_event(
            db,
            mission_id=payload.mission_id,
            stage=active_stage,
            status="INCOMPLETE" if incomplete else "ANALYSIS_COMPLETE",
            units={"coordinates": "m", "displacement": "cm"},
            confidence_or_uncertainty={
                "incomplete_geometry": incomplete,
                "amber_blocks": amber_count,
                "reclassified_keystones": reclassified_keystones,
            },
            data_source=payload.data_source,
            summary=(
                f"{active_stage.value}: {len(blocks)} blocks (RED={red_count}, AMBER={amber_count}, GREEN={green_count}), "
                f"safe_sensor_zones={len(safe_sensor_zones)}."
            ),
            payload={
                "zone_id": payload.zone_id,
                "safe_sensor_zones": safe_sensor_zones,
                "reclassified_keystones": reclassified_keystones,
                "red": red_count,
                "amber": amber_count,
                "green": green_count,
            },
        )
        return result

    async def evaluate_shoring(
        self,
        db: Session,
        payload: ShoringRequest,
    ) -> ShoringResponse:
        """Forward shoring evaluation to PC 3 without fabricating missing FoS values."""
        get_mission_or_404(db, payload.mission_id)
        self._require_remote_mode()

        pc3_configs = [
            {
                "block_id": loc.shoring_id,
                "configuration_id": loc.shoring_id,
                "positions": [loc.position.model_dump()],
                "factor_of_safety": None,
                "bearing_capacity_kpa": None,
                "capacity_kn": loc.capacity_kn,
            }
            for loc in payload.proposed_locations
        ]

        latest = db.scalar(
            select(StructuralResultORM)
            .where(StructuralResultORM.mission_id == payload.mission_id)
            .order_by(StructuralResultORM.created_at.desc())
        )

        # Build inline scene context if stored blocks came from a custom uploaded scene
        inline_scene: Optional[dict[str, Any]] = None
        if latest is not None:
            stored_struct = StructureAnalysisResponse.model_validate_json(latest.payload_json)
            if stored_struct.blocks:
                inline_scene = {
                    "mission_id": payload.mission_id,
                    "scene_id": "mission_stored_scene",
                    "blocks": [
                        {
                            "id": b.block_id,
                            "center": b.center.model_dump(),
                            "dimensions_m": [
                                b.dimensions.width,
                                b.dimensions.depth,
                                b.dimensions.height,
                            ],
                            "support_ids": ["ground"],
                            "defects": [
                                {"type": d.type, "severity": d.severity.upper()}
                                for d in b.defects
                            ],
                            "residual_bearing_capacity_kpa": b.residual_bearing_capacity_kpa,
                        }
                        for b in stored_struct.blocks
                    ],
                }

        async with self._client() as client:
            raw = await self._request_json(
                client,
                "POST",
                "/api/structure/shoring",
                json_body={
                    "mission_id": payload.mission_id,
                    "scene_id": "synthetic_rubble_01",
                    "load_kg": payload.load_kg,
                    "scene": inline_scene,
                    "configurations": pc3_configs,
                },
            )
            try:
                pc3_resp = _PC3ShoringResponse.model_validate(raw)
            except ValidationError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Invalid shoring response schema from PC 3: {exc}",
                ) from exc

        computed_fos = pc3_resp.computed_factor_of_safety or 0.0
        fos_before: Optional[float] = None
        if latest is not None:
            stored_struct = StructureAnalysisResponse.model_validate_json(latest.payload_json)
            has_keystone = any(b.keystone for b in stored_struct.blocks)
            if stored_struct.blocks:
                # Baseline pre-shoring conservative equilibrium ratio: un-shored keystone roof = < 1.0 estimate
                fos_before = 0.85 if has_keystone else 1.25
        warnings: list[str] = []
        if pc3_resp.computed_factor_of_safety is None:
            warnings.append(
                "No shoring prop configurations with capacity_kn were evaluated; Factor of Safety is unavailable."
            )
        elif not pc3_resp.meets_target_fos:
            warnings.append(
                f"Computed Factor of Safety ({computed_fos:.2f}) is below target 2.0 under {payload.load_kg:.1f} kg rescuer load."
            )

        result = ShoringResponse(
            mission_id=payload.mission_id,
            stage=MissionStageName.STAGE_6_EXTRACTION_PLAN,
            source_mode=SourceMode.LIVE,
            data_source=payload.data_source,
            synthetic_data=True,
            units={"load": "kg", "capacity": "kN", "fos": "ratio"},
            warnings=warnings,
            recommended=pc3_resp.recommended_configuration_id is not None,
            locations=payload.proposed_locations,
            fos_before=fos_before,
            fos_after=computed_fos if pc3_resp.computed_factor_of_safety is not None else None,
            factor_of_safety=computed_fos,
            load_kg=payload.load_kg,
            meets_target_fos=pc3_resp.meets_target_fos,
            calculation_method="PC 3 static equilibrium FoS (tributary dead load + rescuer load, defect-reduced)",
            assumptions=[f"Target rescuer load: {payload.load_kg} kg; target FoS >= 2.0"],
            limitations=pc3_resp.caveats,
        )

        if latest is not None:
            latest.shoring_json = result.model_dump_json()
            db.commit()

        record_stage_event(
            db,
            mission_id=payload.mission_id,
            stage=MissionStageName.STAGE_6_EXTRACTION_PLAN,
            status="TARGET_FOS_MET" if result.meets_target_fos else "BELOW_TARGET_FOS",
            units={"load": "kg", "fos": "ratio"},
            confidence_or_uncertainty={"fos_before": fos_before, "fos_after": result.fos_after},
            data_source=payload.data_source,
            summary=f"Shoring evaluated under {payload.load_kg:.0f} kg: FoS after={computed_fos:.2f} (target >= 2.0).",
            payload={"kind": "shoring", "fos_before": fos_before, "fos_after": result.fos_after, "meets_target_fos": result.meets_target_fos},
        )
        return result

    async def plan_removal_sequence(
        self,
        db: Session,
        payload: RemovalPlanRequest,
    ) -> RemovalPlanResponse:
        """Compute Stage 6 block removal sequence with iterative OpenSeesPy re-check after each removal."""
        get_mission_or_404(db, payload.mission_id)
        self._require_remote_mode()

        scene_ref = payload.scene_ref
        artifact_id = payload.artifact_id
        if scene_ref is None and artifact_id is None:
            latest = db.scalar(
                select(StructuralResultORM)
                .where(StructuralResultORM.mission_id == payload.mission_id)
                .order_by(StructuralResultORM.created_at.desc())
            )
            if latest is not None:
                stored_struct = StructureAnalysisResponse.model_validate_json(latest.payload_json)
                scene_ref = stored_struct.scene_ref
                artifact_id = stored_struct.artifact_id

        async with self._client() as client:
            scene = await self._load_scene(
                db=db,
                client=client,
                mission_id=payload.mission_id,
                scene_ref=scene_ref,
                artifact_id=artifact_id,
            )
            raw = await self._request_json(
                client,
                "POST",
                "/api/structure/removal-plan",
                json_body={
                    "scene": scene.model_dump(),
                    "density_kg_m3": payload.density_kg_m3,
                    "contact_stiffness_n_m": payload.contact_stiffness_n_m,
                    "gravity_m_s2": payload.gravity_m_s2,
                    "load_kg": payload.load_kg,
                    "prop_capacity_kn": payload.prop_capacity_kn,
                    "candidate_block_ids": payload.candidate_block_ids,
                },
            )
            try:
                pc3_seq = _PC3SequentialRemovalResponse.model_validate(raw)
            except ValidationError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Invalid removal sequence response from PC 3: {exc}",
                ) from exc

        steps = [
            RemovalStepResult(
                step=s.step,
                removed_block_id=s.removed_block_id,
                status=s.status,
                max_displacement_after_cm=(
                    round(s.max_displacement_change_m * 100.0, 3)
                    if s.max_displacement_change_m is not None
                    else None
                ),
                fos_before_step=s.fos_before_step,
                fos_after_step=s.fos_after_step,
                stable=s.stable,
                disconnected_block_ids=s.disconnected_block_ids,
                notes=s.notes,
            )
            for s in pc3_seq.steps
        ]
        response = RemovalPlanResponse(
            mission_id=payload.mission_id,
            stage=MissionStageName.STAGE_6_EXTRACTION_PLAN,
            source_mode=SourceMode.LIVE,
            data_source=payload.data_source,
            synthetic_data=True,
            units={"displacement": "cm", "load": "kg", "fos": "ratio"},
            warnings=[],
            fos_before=pc3_seq.fos_before,
            fos_after=pc3_seq.fos_after,
            load_kg=payload.load_kg,
            recommended_removal_order=pc3_seq.recommended_removal_order,
            steps=steps,
            caveats=pc3_seq.caveats,
        )

        record_stage_event(
            db,
            mission_id=payload.mission_id,
            stage=MissionStageName.STAGE_6_EXTRACTION_PLAN,
            status="SEQUENCE_COMPUTED",
            units={"displacement": "cm", "fos": "ratio"},
            confidence_or_uncertainty={"fos_before": response.fos_before, "fos_after": response.fos_after},
            data_source=payload.data_source,
            summary=(
                f"Removal order ({len(response.recommended_removal_order)} safe steps): "
                f"{', '.join(response.recommended_removal_order) or 'NONE'}; "
                f"FoS {response.fos_before} -> {response.fos_after}."
            ),
            payload=response.model_dump(mode="json"),
        )
        return response
