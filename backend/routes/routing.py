"""Rescue Planning REST endpoints (PC 1 3D safe route planner)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.dependencies import get_db
from backend.schemas.routing import RoutePlanRequest, RoutePlanResponse
from backend.services import route_planner

router = APIRouter(prefix="/routes", tags=["routing"])


@router.post("", response_model=RoutePlanResponse, status_code=status.HTTP_201_CREATED)
def compute_rescue_route(
    payload: RoutePlanRequest,
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    """Compute and persist a 3D safe rescue route avoiding RED structural blocks."""
    return route_planner.plan_and_store_route(db, payload)


@router.get("", response_model=RoutePlanResponse)
def get_mission_routes(
    mission_id: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    """Return latest persisted rescue routes for a mission."""
    result = route_planner.get_latest_routes(db, mission_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No rescue routes recorded yet for mission '{mission_id}'.",
        )
    return result
