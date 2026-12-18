"""Pydantic schemas for the Advisory AI Assistant (read-only RAG layer)."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from backend.schemas.common import ResponseEnvelope


class AssistantQueryRequest(BaseModel):
    """Question submitted by rescue operator to the advisory assistant."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    question: str = Field(..., min_length=1, max_length=1000)


class AssistantCitation(BaseModel):
    """Grounding source used to answer an operator question."""

    source_type: str
    reference: str
    excerpt: str


class AssistantQueryResponse(ResponseEnvelope):
    """Advisory response grounded strictly in stored mission results and SOPs."""

    answer: str
    advisory_notice: str = (
        "Advisory explanation only. Does not certify structural safety or replace engineering judgment."
    )
    llm_backend: str = "deterministic-rag-fallback"
    citations: list[AssistantCitation] = Field(default_factory=list)
    missing_data: Optional[str] = None
