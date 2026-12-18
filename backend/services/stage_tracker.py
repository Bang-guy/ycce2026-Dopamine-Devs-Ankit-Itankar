"""Service for appending and reading the unified 8-stage mission record in SQLite."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import MissionStageEventORM
from backend.schemas.common import DataSource, MissionStageName
from backend.schemas.mission_loop import MissionStageOverviewResponse, StageLogEntry
from backend.services.mission_service import get_mission_or_404


def record_stage_event(
    db: Session,
    *,
    mission_id: str,
    stage: MissionStageName,
    status: str,
    units: dict[str, str],
    confidence_or_uncertainty: dict[str, Any],
    data_source: DataSource,
    summary: str,
    payload: dict[str, Any],
) -> StageLogEntry:
    """Append a stage event row onto the mission's persistent stage history."""
    row = MissionStageEventORM(
        mission_id=mission_id,
        stage_name=stage.value,
        status=status,
        data_source=data_source,
        units_json=json.dumps(units),
        uncertainty_json=json.dumps(confidence_or_uncertainty),
        summary=summary,
        payload_json=json.dumps(payload),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_entry(row)


def _to_entry(row: MissionStageEventORM) -> StageLogEntry:
    try:
        units = json.loads(row.units_json or "{}")
    except json.JSONDecodeError:
        units = {}
    try:
        uncertainty = json.loads(row.uncertainty_json or "{}")
    except json.JSONDecodeError:
        uncertainty = {}
    try:
        payload = json.loads(row.payload_json or "{}")
    except json.JSONDecodeError:
        payload = {}

    return StageLogEntry(
        id=row.id,
        mission_id=row.mission_id,
        stage=MissionStageName(row.stage_name),
        timestamp=row.created_at,
        status=row.status,
        units=units,
        confidence_or_uncertainty=uncertainty,
        data_source="real" if row.data_source == "real" else "simulated",
        summary=row.summary,
        payload=payload,
    )


def get_mission_stage_overview(db: Session, mission_id: str) -> MissionStageOverviewResponse:
    """Return ordered stage execution log and unique completed stage list for a mission."""
    get_mission_or_404(db, mission_id)
    rows = list(
        db.scalars(
            select(MissionStageEventORM)
            .where(MissionStageEventORM.mission_id == mission_id)
            .order_by(MissionStageEventORM.id.asc())
        ).all()
    )
    entries = [_to_entry(r) for r in rows]
    seen: list[MissionStageName] = []
    for entry in entries:
        if entry.stage not in seen:
            seen.append(entry.stage)

    return MissionStageOverviewResponse(
        mission_id=mission_id,
        completed_stages=seen,
        latest_stage=entries[-1].stage if entries else None,
        stages=entries,
    )
