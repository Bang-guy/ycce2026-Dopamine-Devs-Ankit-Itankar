"""Life Detection gateway routes forwarding PC 1 requests to PC 2 (:8001)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.dependencies import get_app_settings, get_db
from backend.schemas.detection import DetectionAnalyzeRequest, DetectionResultResponse
from backend.services.pc2_gateway import PC2Gateway
from backend.services.ws_manager import ws_manager

router = APIRouter(prefix="/detection", tags=["detection-gateway"])


@router.post("/analyze", response_model=DetectionResultResponse)
async def analyze_detection(
    payload: DetectionAnalyzeRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> DetectionResultResponse:
    """Invoke PC 2 Life Detection Engine, validate output, and persist in SQLite."""
    gateway = PC2Gateway(settings=settings)
    result = await gateway.analyze_detection(db=db, payload=payload)
    await ws_manager.broadcast(
        "detection_updated",
        payload.mission_id,
        {
            "zone_id": result.zone_id,
            "survey_status": result.survey_status.value,
            "detected": result.detected,
            "signal_type": result.signal_type.value,
            "decoy_rejected": result.decoy_rejected,
        },
    )
    return result
