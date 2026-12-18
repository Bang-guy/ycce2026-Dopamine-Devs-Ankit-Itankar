"""Structural Intelligence gateway routes forwarding PC 1 requests to PC 3 (:8002)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.database.models import MissionStageEventORM
from backend.dependencies import get_app_settings, get_db
from backend.schemas.common import MissionStageName, SourceMode
from backend.schemas.structural import (
    RemovalPlanRequest,
    RemovalPlanResponse,
    ShoringRequest,
    ShoringResponse,
    StructureAnalysisResponse,
    StructureAnalyzeRequest,
)
from backend.services.pc3_gateway import PC3Gateway
from backend.services.ws_manager import ws_manager

router = APIRouter(prefix="/structure", tags=["structural-gateway"])


@router.post("/analyze", response_model=StructureAnalysisResponse)
async def analyze_structure(
    payload: StructureAnalyzeRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> StructureAnalysisResponse:
    """Invoke PC 3 Structural Engine over LAN, validate response, and persist to SQLite."""
    gateway = PC3Gateway(settings=settings)
    result = await gateway.analyze_structure(db=db, payload=payload)
    await ws_manager.broadcast(
        "structure_updated",
        payload.mission_id,
        {"block_count": len(result.blocks), "incomplete": result.incomplete_geometry},
    )
    return result


@router.post("/shoring", response_model=ShoringResponse)
async def evaluate_shoring(
    payload: ShoringRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> ShoringResponse:
    """Invoke PC 3 shoring evaluation endpoint and persist validated results."""
    gateway = PC3Gateway(settings=settings)
    result = await gateway.evaluate_shoring(db=db, payload=payload)
    await ws_manager.broadcast(
        "shoring_updated",
        payload.mission_id,
        {"meets_target_fos": result.meets_target_fos},
    )
    return result


@router.post("/removal-plan", response_model=RemovalPlanResponse)
async def compute_removal_plan(
    payload: RemovalPlanRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> RemovalPlanResponse:
    """Compute Stage 6 block removal order with stability re-check after each removal."""
    gateway = PC3Gateway(settings=settings)
    result = await gateway.plan_removal_sequence(db=db, payload=payload)
    await ws_manager.broadcast(
        "structure_updated",
        payload.mission_id,
        {"removal_steps": len(result.steps)},
    )
    return result


@router.get("/removal-plan", response_model=RemovalPlanResponse)
def get_persisted_removal_plan(
    mission_id: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
) -> RemovalPlanResponse:
    """Fetch latest persisted Stage 6 sequential removal plan for a mission."""
    rows = list(
        db.scalars(
            select(MissionStageEventORM)
            .where(
                MissionStageEventORM.mission_id == mission_id,
                MissionStageEventORM.stage_name == MissionStageName.STAGE_6_EXTRACTION_PLAN.value,
                MissionStageEventORM.status == "SEQUENCE_COMPUTED",
            )
            .order_by(MissionStageEventORM.id.desc())
        ).all()
    )
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No sequential removal plan recorded yet for mission '{mission_id}'.",
        )
    parsed = RemovalPlanResponse.model_validate_json(rows[0].payload_json)
    parsed.source_mode = SourceMode.CACHED
    return parsed
