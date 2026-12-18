"""Business logic for Mission Control persistence and device tracking."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import DeviceORM, MissionORM
from backend.schemas.mission import (
    DeviceRegistration,
    DeviceResponse,
    MissionCreate,
    MissionResponse,
    MissionStatus,
    MissionUpdate,
)


def _generate_next_mission_id(db: Session) -> str:
    """Generate sequential MISSION_001-style ID that does not collide with existing IDs."""
    existing_ids = set(db.scalars(select(MissionORM.mission_id)).all())
    idx = 1
    while f"MISSION_{idx:03d}" in existing_ids:
        idx += 1
    return f"MISSION_{idx:03d}"


def _to_mission_response(mission: MissionORM) -> MissionResponse:
    """Convert MissionORM into serialized MissionResponse."""
    try:
        metadata = json.loads(mission.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {}

    devices = [
        DeviceResponse(
            mission_id=d.mission_id,
            device_id=d.device_id,
            device_name=d.device_name,
            platform=d.platform,
            status=d.status,
            last_seen=d.last_seen,
        )
        for d in mission.devices
    ]

    unique_stages = list(dict.fromkeys(e.stage_name for e in mission.stage_events))
    return MissionResponse(
        mission_id=mission.mission_id,
        title=mission.title,
        location=mission.location,
        incident_notes=mission.incident_notes,
        status=MissionStatus(mission.status),
        metadata=metadata,
        created_at=mission.created_at,
        updated_at=mission.updated_at,
        has_triage_result=len(mission.triage_results) > 0,
        has_detection_result=len(mission.detection_results) > 0,
        has_structural_result=len(mission.structural_results) > 0,
        has_route_plan=len(mission.routes) > 0,
        has_outcome_feedback=len(mission.outcomes) > 0,
        completed_stages=unique_stages,
        connected_devices=devices,
    )


def list_missions(db: Session) -> list[MissionResponse]:
    """Return all missions ordered by most recently updated first."""
    missions = db.scalars(select(MissionORM).order_by(MissionORM.updated_at.desc())).all()
    return [_to_mission_response(m) for m in missions]


def get_mission_or_404(db: Session, mission_id: str) -> MissionORM:
    """Fetch a mission by mission_id or raise HTTP 404."""
    mission = db.scalar(select(MissionORM).where(MissionORM.mission_id == mission_id))
    if mission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mission '{mission_id}' not found.",
        )
    return mission


def create_mission(db: Session, payload: MissionCreate) -> MissionResponse:
    """Create and persist a new rescue mission."""
    mission_id = payload.mission_id or _generate_next_mission_id(db)
    existing = db.scalar(select(MissionORM).where(MissionORM.mission_id == mission_id))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Mission '{mission_id}' already exists.",
        )

    mission = MissionORM(
        mission_id=mission_id,
        title=payload.title.strip(),
        location=payload.location.strip(),
        incident_notes=payload.incident_notes.strip(),
        status=MissionStatus.CREATED.value,
        metadata_json=json.dumps(payload.metadata),
    )
    db.add(mission)
    db.commit()
    db.refresh(mission)
    return _to_mission_response(mission)


def get_mission_detail(db: Session, mission_id: str) -> MissionResponse:
    """Return serialized mission details for a given mission_id."""
    mission = get_mission_or_404(db, mission_id)
    return _to_mission_response(mission)


def update_mission(db: Session, mission_id: str, payload: MissionUpdate) -> MissionResponse:
    """Update fields or status on an existing mission."""
    mission = get_mission_or_404(db, mission_id)
    if payload.title is not None:
        mission.title = payload.title.strip()
    if payload.location is not None:
        mission.location = payload.location.strip()
    if payload.incident_notes is not None:
        mission.incident_notes = payload.incident_notes.strip()
    if payload.status is not None:
        mission.status = payload.status.value
    if payload.metadata is not None:
        mission.metadata_json = json.dumps(payload.metadata)
    mission.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(mission)
    return _to_mission_response(mission)


def register_device(
    db: Session, mission_id: str, payload: DeviceRegistration
) -> DeviceResponse:
    """Register or refresh heartbeat for a LAN device assigned to a mission."""
    get_mission_or_404(db, mission_id)
    now = datetime.now(timezone.utc)
    device = db.scalar(
        select(DeviceORM).where(
            DeviceORM.mission_id == mission_id,
            DeviceORM.device_id == payload.device_id,
        )
    )
    if device is None:
        device = DeviceORM(
            mission_id=mission_id,
            device_id=payload.device_id,
            device_name=payload.device_name,
            platform=payload.platform,
            status="connected",
            last_seen=now,
        )
        db.add(device)
    else:
        device.device_name = payload.device_name
        device.platform = payload.platform
        device.status = "connected"
        device.last_seen = now

    db.commit()
    db.refresh(device)
    return DeviceResponse(
        mission_id=device.mission_id,
        device_id=device.device_id,
        device_name=device.device_name,
        platform=device.platform,
        status=device.status,
        last_seen=device.last_seen,
    )


def delete_mission(db: Session, mission_id: str) -> None:
    """Delete a mission and all cascaded SQLite records."""
    mission = get_mission_or_404(db, mission_id)
    db.delete(mission)
    db.commit()
