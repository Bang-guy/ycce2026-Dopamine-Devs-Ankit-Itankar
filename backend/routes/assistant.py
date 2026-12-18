"""Read-only Advisory Assistant REST endpoint grounded in SQLite & local docs."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.dependencies import get_db
from backend.schemas.assistant import AssistantQueryRequest, AssistantQueryResponse
from backend.services import assistant_service

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("", response_model=AssistantQueryResponse)
def query_advisory_assistant(
    payload: AssistantQueryRequest,
    db: Session = Depends(get_db),
) -> AssistantQueryResponse:
    """Answer an operator question strictly from stored mission records and local SOPs."""
    return assistant_service.answer_mission_question(db, payload)
