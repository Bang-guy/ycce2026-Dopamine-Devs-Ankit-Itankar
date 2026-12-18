"""Stage 1 Macro Triage API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.dependencies import get_db
from backend.schemas.mission_loop import TriageAnalyzeRequest, TriageAnalyzeResponse
from backend.services.triage_service import analyze_triage, get_latest_triage
from backend.services.ws_manager import ws_manager

router = APIRouter(prefix="/triage", tags=["triage"])


@router.post("/analyze", response_model=TriageAnalyzeResponse)
async def run_macro_triage(
    payload: TriageAnalyzeRequest,
    db: Session = Depends(get_db),
) -> TriageAnalyzeResponse:
    """Run Stage 1 rule-based burial-zone priority heuristic (never claims human detection)."""
    res = analyze_triage(db, payload)
    await ws_manager.broadcast(
        "mission_updated",
        payload.mission_id,
        {"stage": "STAGE_1_MACRO_TRIAGE", "zones": len(res.zones)},
    )
    return res


@router.get("/results", response_model=TriageAnalyzeResponse)
def get_macro_triage_results(
    mission_id: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
) -> TriageAnalyzeResponse:
    """Fetch latest Stage 1 Macro Triage heatmap result from SQLite."""
    return get_latest_triage(db, mission_id)
