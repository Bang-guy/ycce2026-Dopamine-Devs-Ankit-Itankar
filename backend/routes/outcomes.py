"""Stage 8 Outcome Feedback & Evaluation Metrics endpoints (SIMULATED at hackathon)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.dependencies import get_db
from backend.schemas.mission_loop import OutcomeCreateRequest, OutcomeSummaryResponse
from backend.services.outcome_service import (
    delete_outcome_entry,
    get_outcome_summary,
    record_outcome,
)
from backend.services.ws_manager import ws_manager

router = APIRouter(prefix="/outcomes", tags=["outcomes"])


@router.get("/{mission_id}", response_model=OutcomeSummaryResponse)
def get_mission_outcomes(
    mission_id: str,
    db: Session = Depends(get_db),
) -> OutcomeSummaryResponse:
    """Fetch simulated outcome entries and computed Stage 8 evaluation metrics."""
    return get_outcome_summary(db, mission_id)


@router.post("/{mission_id}", response_model=OutcomeSummaryResponse, status_code=status.HTTP_201_CREATED)
async def create_mission_outcome(
    mission_id: str,
    payload: OutcomeCreateRequest,
    db: Session = Depends(get_db),
) -> OutcomeSummaryResponse:
    """Record a simulated post-rescue outcome and recompute precision/recall/mean error."""
    res = record_outcome(db, mission_id, payload)
    await ws_manager.broadcast(
        "mission_updated",
        mission_id,
        {"stage": "STAGE_8_OUTCOME_FEEDBACK", "entries": len(res.entries)},
    )
    return res


@router.delete("/{mission_id}/{entry_id}", response_model=OutcomeSummaryResponse)
async def remove_mission_outcome(
    mission_id: str,
    entry_id: int,
    db: Session = Depends(get_db),
) -> OutcomeSummaryResponse:
    """Remove a simulated outcome entry and return recomputed metrics."""
    res = delete_outcome_entry(db, mission_id, entry_id)
    await ws_manager.broadcast(
        "mission_updated",
        mission_id,
        {"stage": "STAGE_8_OUTCOME_FEEDBACK", "entries": len(res.entries)},
    )
    return res
