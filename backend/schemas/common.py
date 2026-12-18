"""Common Pydantic schemas shared across all SUB-SURFACE API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class SourceMode(str, Enum):
    """Origin of a returned engineering or mission result."""

    LIVE = "live"
    MOCK = "mock"
    CACHED = "cached"


class Point3D(BaseModel):
    """3D Cartesian coordinate in metres."""

    x: float = Field(..., description="X coordinate in metres")
    y: float = Field(..., description="Y coordinate in metres")
    z: float = Field(..., description="Z elevation/depth in metres")


class Dimensions3D(BaseModel):
    """Axis-aligned block dimensions in metres."""

    width: float = Field(..., gt=0, description="Width along X in metres")
    height: float = Field(..., gt=0, description="Height along Z in metres")
    depth: float = Field(..., gt=0, description="Depth along Y in metres")


class ResponseEnvelope(BaseModel):
    """Standard metadata envelope required on all engineering outputs."""

    mission_id: str = Field(..., min_length=1, max_length=64)
    timestamp: datetime = Field(default_factory=utc_now)
    source_mode: SourceMode = SourceMode.MOCK
    synthetic_data: bool = True
    warnings: list[str] = Field(default_factory=list)


class EngineHealth(BaseModel):
    """Connectivity status for a remote or mocked engineering service."""

    mode: str
    reachable: bool
    url: Optional[str] = None
    latency_ms: Optional[float] = None
    detail: Optional[str] = None


class DatabaseHealth(BaseModel):
    """SQLite database health summary."""

    connected: bool
    path: str


class HealthResponse(BaseModel):
    """Response schema for GET /api/health."""

    status: str
    service: str
    version: str
    timestamp: datetime = Field(default_factory=utc_now)
    offline_ready: bool = True
    database: DatabaseHealth
    engines: dict[str, EngineHealth]
