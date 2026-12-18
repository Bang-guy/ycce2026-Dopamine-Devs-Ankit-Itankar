"""Mission Control REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.dependencies import get_db
from backend.schemas.mission import (
    DeviceRegistration,
    DeviceResponse,
    MissionCreate,
    MissionListResponse,
    MissionResponse,
    MissionUpdate,
)
from backend.schemas.mission_loop import MissionStageOverviewResponse
from backend.services import mission_service
from backend.services.stage_tracker import get_mission_stage_overview
from backend.services.ws_manager import ws_manager

router = APIRouter(prefix="/mission", tags=["missions"])


@router.get("", response_model=MissionListResponse)
def list_missions(db: Session = Depends(get_db)) -> MissionListResponse:
    """List all rescue missions."""
    missions = mission_service.list_missions(db)
    return MissionListResponse(count=len(missions), missions=missions)


@router.post("", response_model=MissionResponse, status_code=status.HTTP_201_CREATED)
async def create_mission(
    payload: MissionCreate,
    db: Session = Depends(get_db),
) -> MissionResponse:
    """Create a new rescue mission."""
    created = mission_service.create_mission(db, payload)
    await ws_manager.broadcast("mission_updated", created.mission_id, {"action": "created"})
    return created


@router.get("/{mission_id}/stages", response_model=MissionStageOverviewResponse)
def get_mission_stages(
    mission_id: str,
    db: Session = Depends(get_db),
) -> MissionStageOverviewResponse:
    """Return the unified 8-stage execution log appended under mission_id."""
    return get_mission_stage_overview(db, mission_id)


@router.get("/{mission_id}", response_model=MissionResponse)
def get_mission(mission_id: str, db: Session = Depends(get_db)) -> MissionResponse:
    """Fetch a single mission by ID."""
    return mission_service.get_mission_detail(db, mission_id)


@router.patch("/{mission_id}", response_model=MissionResponse)
async def update_mission(
    mission_id: str,
    payload: MissionUpdate,
    db: Session = Depends(get_db),
) -> MissionResponse:
    """Update mission metadata or status."""
    updated = mission_service.update_mission(db, mission_id, payload)
    await ws_manager.broadcast(
        "mission_updated",
        mission_id,
        {"action": "updated", "status": updated.status.value},
    )
    return updated


@router.delete("/{mission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mission(mission_id: str, db: Session = Depends(get_db)) -> None:
    """Delete a rescue mission and its persisted child records."""
    mission_service.delete_mission(db, mission_id)
    await ws_manager.broadcast("mission_updated", mission_id, {"action": "deleted"})


@router.post(
    "/{mission_id}/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_mission_device(
    mission_id: str,
    payload: DeviceRegistration,
    db: Session = Depends(get_db),
) -> DeviceResponse:
    """Register or heartbeat a LAN rescue device on a mission."""
    return mission_service.register_device(db, mission_id, payload)
