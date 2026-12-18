"""Pydantic schemas for Mission Control endpoints."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field

from backend.schemas.common import utc_now


class MissionStatus(str, Enum):
    """Lifecycle states for a disaster rescue mission."""

    CREATED = "CREATED"
    ACTIVE = "ACTIVE"
    UNDER_ANALYSIS = "UNDER_ANALYSIS"
    RESCUE_PLANNING = "RESCUE_PLANNING"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"


class DeviceRegistration(BaseModel):
    """Rescue squad device connected over local LAN."""

    device_id: str = Field(..., min_length=1, max_length=64)
    device_name: str = Field(..., min_length=1, max_length=120)
    platform: str = Field(default="unknown", max_length=64)


class DeviceResponse(DeviceRegistration):
    """Persisted device status entry."""

    mission_id: str
    status: str = "connected"
    last_seen: datetime = Field(default_factory=utc_now)


class MissionCreate(BaseModel):
    """Request payload for creating a mission."""

    mission_id: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Optional explicit mission ID (auto-generated if omitted)",
    )
    title: str = Field(..., min_length=1, max_length=200)
    location: str = Field(..., min_length=1, max_length=200)
    incident_notes: str = Field(default="", max_length=2000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MissionUpdate(BaseModel):
    """Request payload for updating mission state or metadata."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    location: Optional[str] = Field(default=None, min_length=1, max_length=200)
    incident_notes: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[MissionStatus] = None
    metadata: Optional[dict[str, Any]] = None


class MissionResponse(BaseModel):
    """Mission resource returned by Mission Control endpoints."""

    mission_id: str
    title: str
    location: str
    incident_notes: str
    status: MissionStatus
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    has_triage_result: bool = False
    has_detection_result: bool = False
    has_structural_result: bool = False
    has_route_plan: bool = False
    has_outcome_feedback: bool = False
    completed_stages: list[str] = Field(default_factory=list)
    connected_devices: list[DeviceResponse] = Field(default_factory=list)


class MissionListResponse(BaseModel):
    """List wrapper for GET /api/mission."""

    count: int
    missions: list[MissionResponse]
