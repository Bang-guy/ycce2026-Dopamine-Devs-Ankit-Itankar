"""Validated file upload endpoints for sensor waveforms and 3D rubble scenes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.dependencies import get_app_settings, get_db
from backend.schemas.upload import (
    ArtifactType,
    UploadedArtifactListResponse,
    UploadedArtifactResponse,
)
from backend.services import upload_service
from backend.services.ws_manager import ws_manager

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post(
    "/{mission_id}",
    response_model=UploadedArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_artifact(
    mission_id: str,
    artifact_type: ArtifactType = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> UploadedArtifactResponse:
    """Safely validate and store an original sensor recording or rubble geometry file."""
    saved = await upload_service.save_uploaded_artifact(
        db=db,
        settings=settings,
        mission_id=mission_id,
        artifact_type=artifact_type,
        upload=file,
    )
    await ws_manager.broadcast(
        "artifact_uploaded",
        mission_id,
        {"artifact_type": saved.artifact_type.value, "filename": saved.filename},
    )
    return saved


@router.get("/{mission_id}", response_model=UploadedArtifactListResponse)
def list_artifacts(
    mission_id: str,
    db: Session = Depends(get_db),
) -> UploadedArtifactListResponse:
    """List preserved sensor and rubble uploads for a mission."""
    artifacts = upload_service.list_uploaded_artifacts(db, mission_id)
    return UploadedArtifactListResponse(
        mission_id=mission_id,
        count=len(artifacts),
        artifacts=artifacts,
    )


@router.delete("/{mission_id}/{artifact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_artifact(
    mission_id: str,
    artifact_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> None:
    """Delete an uploaded artifact from SQLite and local upload storage."""
    upload_service.delete_uploaded_artifact(
        db=db,
        settings=settings,
        mission_id=mission_id,
        artifact_id=artifact_id,
    )
    await ws_manager.broadcast(
        "artifact_deleted",
        mission_id,
        {"artifact_id": artifact_id},
    )
