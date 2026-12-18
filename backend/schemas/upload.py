"""Pydantic schemas for preserved sensor and 3D rubble artifact uploads."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class ArtifactType(str, Enum):
    """Supported upload categories matching Stage 1, PC 2, and PC 3 inputs."""

    SIGNAL = "signal"
    RUBBLE = "rubble"
    SITEMAP = "sitemap"


class UploadedArtifactResponse(BaseModel):
    """Metadata returned after safely storing a sensor or rubble file."""

    id: int
    mission_id: str
    artifact_type: ArtifactType
    filename: str
    stored_path: str
    size_bytes: int
    sha256: str
    created_at: datetime


class UploadedArtifactListResponse(BaseModel):
    """List wrapper for GET /api/uploads/{mission_id}."""

    mission_id: str
    count: int
    artifacts: list[UploadedArtifactResponse]
