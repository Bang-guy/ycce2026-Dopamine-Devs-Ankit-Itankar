"""Structural Intelligence gateway routes forwarding PC 1 requests to PC 3 (:8002)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.dependencies import get_app_settings, get_db
from backend.schemas.structural import (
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
