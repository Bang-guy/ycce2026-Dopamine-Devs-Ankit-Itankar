"""Pydantic schemas for Rescue Planning Engine (3D safe pathfinding)."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from backend.schemas.common import Point3D, ResponseEnvelope


class RoutePlanRequest(BaseModel):
    """Request payload for POST /api/routes."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    entry_hole_id: Optional[str] = None
    target: Optional[Point3D] = None
    clearance_m: float = Field(default=0.5, gt=0, le=3.0)


class RescueRoute(BaseModel):
    """Computed candidate access/extraction path."""

    route_id: str
    entry_hole_id: str
    waypoints: list[Point3D]
    total_length_m: float = Field(..., ge=0)
    risk_level: str = Field(..., pattern=r"^(LOW|MODERATE|HIGH|UNCERTAIN)$")
    uncertain_geometry: bool = False
    avoided_red_blocks: list[str] = Field(default_factory=list)
    amber_zones_crossed: list[str] = Field(default_factory=list)
    shoring_required: bool = False
    notes: str = ""


class RoutePlanResponse(ResponseEnvelope):
    """Response payload for GET/POST /api/routes."""

    target: Optional[Point3D] = None
    routes: list[RescueRoute] = Field(default_factory=list)
