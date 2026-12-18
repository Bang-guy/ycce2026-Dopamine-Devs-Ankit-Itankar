"""Stage 8 Outcome Feedback persistence & independent KPI metrics calculation.

All hackathon evaluation outcomes are labelled 'simulated' everywhere in APIs and reports.
"""

from __future__ import annotations

import math
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import RescueOutcomeORM
from backend.schemas.common import MissionStageName, SourceMode
from backend.schemas.mission_loop import (
    OutcomeCategory,
    OutcomeCreateRequest,
    OutcomeEntryResponse,
    OutcomeMetrics,
    OutcomeSummaryResponse,
)
from backend.services.mission_service import get_mission_or_404
from backend.services.stage_tracker import record_stage_event


def compute_outcome_metrics(entries: list[OutcomeEntryResponse]) -> OutcomeMetrics:
    """Independently compute Stage 8 detection & localization evaluation metrics."""
    people_rescued = 0
    correct = 0
    wrong = 0
    false_alarms = 0
    missed = 0
    errors: list[float] = []

    for e in entries:
        if e.outcome_category == OutcomeCategory.PERSON_FOUND:
            correct += 1
            people_rescued += max(1, e.people_found_count)
        elif e.outcome_category == OutcomeCategory.NOBODY_THERE:
            wrong += 1
            false_alarms += 1
        elif e.outcome_category == OutcomeCategory.MISSED_PERSON_FOUND:
            missed += 1
            people_rescued += max(1, e.people_found_count)

        if e.distance_error_m is not None:
            errors.append(e.distance_error_m)

    denom_prec = correct + false_alarms
    denom_rec = correct + missed
    return OutcomeMetrics(
        people_rescued=people_rescued,
        correct_detections=correct,
        wrong_detections=wrong,
        false_alarms=false_alarms,
        missed_detections=missed,
        precision=round(correct / denom_prec, 3) if denom_prec > 0 else None,
        recall=round(correct / denom_rec, 3) if denom_rec > 0 else None,
        mean_localization_error_m=(
            round(sum(errors) / len(errors), 3) if errors else None
        ),
    )


def get_outcome_summary(db: Session, mission_id: str) -> OutcomeSummaryResponse:
    """Load persisted Stage 8 outcomes and compute metrics for a mission."""
    get_mission_or_404(db, mission_id)
    rows = list(
        db.scalars(
            select(RescueOutcomeORM)
            .where(RescueOutcomeORM.mission_id == mission_id)
            .order_by(RescueOutcomeORM.id.asc())
        ).all()
    )
    entries = [OutcomeEntryResponse.model_validate_json(r.payload_json) for r in rows]
    metrics = compute_outcome_metrics(entries)
    return OutcomeSummaryResponse(
        mission_id=mission_id,
        stage=MissionStageName.STAGE_8_OUTCOME_FEEDBACK,
        source_mode=SourceMode.CACHED if entries else SourceMode.LIVE,
        data_source="simulated",
        synthetic_data=True,
        units={"localization_error": "m", "precision": "0-1", "recall": "0-1"},
        warnings=(
            ["SIMULATED DATA: Post-rescue outcome entries represent hackathon test inputs, not real rescue field logs."]
            if entries
            else []
        ),
        entries=entries,
        metrics=metrics,
    )


def record_outcome(
    db: Session,
    mission_id: str,
    payload: OutcomeCreateRequest,
) -> OutcomeSummaryResponse:
    """Record a post-rescue feedback outcome, recompute metrics, and append Stage 8 log."""
    get_mission_or_404(db, mission_id)

    distance_error = payload.distance_error_m
    if (
        distance_error is None
        and payload.estimated_coordinates is not None
        and payload.actual_coordinates is not None
    ):
        a = payload.estimated_coordinates
        b = payload.actual_coordinates
        distance_error = round(
            math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2),
            3,
        )

    people_count = payload.people_found_count
    if payload.outcome_category in (
        OutcomeCategory.PERSON_FOUND,
        OutcomeCategory.MISSED_PERSON_FOUND,
    ) and people_count == 0:
        people_count = 1
    elif payload.outcome_category == OutcomeCategory.NOBODY_THERE:
        people_count = 0

    placeholder = RescueOutcomeORM(
        mission_id=mission_id,
        data_source=payload.data_source,
        payload_json="{}",
    )
    db.add(placeholder)
    db.flush()

    entry = OutcomeEntryResponse(
        id=placeholder.id,
        mission_id=mission_id,
        zone_id=payload.zone_id,
        detection_detected=payload.detection_detected,
        estimated_coordinates=payload.estimated_coordinates,
        actual_coordinates=payload.actual_coordinates,
        distance_error_m=distance_error,
        outcome_category=payload.outcome_category,
        people_found_count=people_count,
        notes=payload.notes.strip(),
        data_source=payload.data_source,
    )
    placeholder.payload_json = entry.model_dump_json()
    db.commit()

    summary = get_outcome_summary(db, mission_id)
    summary.source_mode = SourceMode.LIVE

    record_stage_event(
        db,
        mission_id=mission_id,
        stage=MissionStageName.STAGE_8_OUTCOME_FEEDBACK,
        status="SIMULATED_OUTCOME_RECORDED",
        units={"localization_error": "m", "precision": "0-1", "recall": "0-1"},
        confidence_or_uncertainty={
            "simulated_only": True,
            "precision": summary.metrics.precision,
            "recall": summary.metrics.recall,
            "mean_localization_error_m": summary.metrics.mean_localization_error_m,
        },
        data_source=payload.data_source,
        summary=(
            f"[SIMULATED] Recorded {payload.outcome_category.value}: rescued={summary.metrics.people_rescued}, "
            f"precision={summary.metrics.precision}, recall={summary.metrics.recall}."
        ),
        payload=summary.metrics.model_dump(),
    )
    return summary


def delete_outcome_entry(db: Session, mission_id: str, entry_id: int) -> OutcomeSummaryResponse:
    """Delete a specific simulated Stage 8 entry and return updated metrics."""
    get_mission_or_404(db, mission_id)
    row = db.scalar(
        select(RescueOutcomeORM).where(
            RescueOutcomeORM.id == entry_id,
            RescueOutcomeORM.mission_id == mission_id,
        )
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Outcome entry {entry_id} not found for mission '{mission_id}'.",
        )
    db.delete(row)
    db.commit()
    return get_outcome_summary(db, mission_id)
