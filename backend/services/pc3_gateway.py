"""HTTP gateway adapter translating between PC 1 contracts and PC 3 (:8002) API.

PC 3 runs independently on Python 3.11 + OpenSeesPy over local LAN.
This adapter never fabricates structural safety, displacements, or FoS values.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal, Optional

import httpx
from fastapi import HTTPException, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.database.models import StructuralResultORM, UploadedArtifactORM
from backend.schemas.common import Dimensions3D, Point3D, SourceMode
from backend.schemas.structural import (
    BlockClassification,
    DefectInfo,
    EntryHole,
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
        try:
            resp = await client.request(method, path, json=json_body)
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    f"PC 3 Structural Engine unreachable at {self.settings.pc3_base_url}: "
                    f"{type(exc).__name__}"
                ),
            ) from exc
        except httpx.TimeoutException as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail=f"PC 3 Structural Engine timed out at {self.settings.pc3_base_url}{path}.",
            ) from exc
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    f"PC 3 Structural Engine unreachable at {self.settings.pc3_base_url}: "
                    f"{type(exc).__name__}"
                ),
            ) from exc

        if resp.status_code == 404:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"PC 3 resource not found at {path}.",
            )
        if resp.status_code == 422:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"PC 3 rejected structural request: {resp.text}",
            )
        if resp.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"PC 3 Structural Engine returned HTTP {resp.status_code}.",
            )

        try:
            return resp.json()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="PC 3 Structural Engine returned invalid JSON.",
            ) from exc

    async def analyze_structure(
        self,
        db: Session,
        payload: StructureAnalyzeRequest,
    ) -> StructureAnalysisResponse:
        """Load scenario or uploaded JSON scene, run removal surrogate + classification, persist to SQLite."""
        get_mission_or_404(db, payload.mission_id)
        self._require_remote_mode()
        scene_id = _extract_scene_id(payload.scene_ref)

        uploaded_scene_raw: Optional[dict[str, Any]] = None
        if payload.artifact_id is not None:
            art = db.scalar(
                select(UploadedArtifactORM).where(
                    UploadedArtifactORM.id == payload.artifact_id,
                    UploadedArtifactORM.mission_id == payload.mission_id,
                    UploadedArtifactORM.artifact_type == "rubble",
                )
            )
            if art is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Uploaded rubble artifact {payload.artifact_id} not found for mission '{payload.mission_id}'.",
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

        async with self._client() as client:
            if uploaded_scene_raw is not None:
                raw_scene = uploaded_scene_raw
            else:
                raw_scene = await self._request_json(
                    client, "GET", f"/api/structure/scenarios/{scene_id}"
                )
            try:
                scene = _PC3RubbleScene.model_validate(raw_scene)
            except ValidationError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
                    if uploaded_scene_raw is not None
                    else status.HTTP_502_BAD_GATEWAY,
                    detail=f"Invalid rubble scene schema: {exc}",
                ) from exc

            raw_removals = await self._request_json(
                client,
                "POST",
                "/api/structure/analyze-removals",
                json_body={
                    "scene": scene.model_dump(),
                    "density_kg_m3": payload.density_kg_m3,
                    "contact_stiffness_n_m": payload.contact_stiffness_n_m,
                    "gravity_m_s2": payload.gravity_m_s2,
                    "applied_loads_n": {},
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
                    classification=BlockClassification(item.classification),
                    displacement_cm=displacement_cm,
                    keystone=item.block_id in keystone_set
                    or bool(outcome and outcome.is_keystone),
                    residual_bearing_capacity_kpa=item.residual_bearing_capacity_kpa,
                    defects=[
                        DefectInfo(
                            type=d.type,
                            severity=d.severity.lower(),
                            confidence=1.0,
                        )
                        for d in src_block.defects
                    ],
                    notes=item.reason,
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
            source_mode=SourceMode.LIVE,
            synthetic_data=payload.synthetic_data,
            warnings=warnings,
            incomplete_geometry=incomplete,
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
            source_mode=SourceMode.LIVE,
            synthetic_data=True,
            warnings=warnings,
            recommended=pc3_resp.recommended_configuration_id is not None,
            locations=payload.proposed_locations,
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

        return result
