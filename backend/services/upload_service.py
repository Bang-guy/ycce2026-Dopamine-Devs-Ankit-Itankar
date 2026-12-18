"""Validated local file storage preserving original sensor and rubble artifacts."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.database.models import UploadedArtifactORM
from backend.schemas.upload import ArtifactType, UploadedArtifactResponse
from backend.services.mission_service import get_mission_or_404

ALLOWED_EXTENSIONS: dict[ArtifactType, set[str]] = {
    ArtifactType.SIGNAL: {".csv", ".wav", ".json"},
    ArtifactType.RUBBLE: {".json", ".obj", ".ply", ".stl", ".glb"},
    ArtifactType.SITEMAP: {".png", ".jpg", ".jpeg", ".webp", ".json", ".geojson"},
}
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB guard for 8-16 GB RAM laptops


def _sanitize_filename(raw_name: str | None) -> str:
    base = Path(raw_name or "upload.bin").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return cleaned or "upload.bin"


def _to_response(row: UploadedArtifactORM) -> UploadedArtifactResponse:
    return UploadedArtifactResponse(
        id=row.id,
        mission_id=row.mission_id,
        artifact_type=ArtifactType(row.artifact_type),
        filename=row.filename,
        stored_path=row.stored_path,
        size_bytes=row.size_bytes,
        sha256=row.sha256,
        created_at=row.created_at,
    )


async def save_uploaded_artifact(
    db: Session,
    settings: Settings,
    mission_id: str,
    artifact_type: ArtifactType,
    upload: UploadFile,
) -> UploadedArtifactResponse:
    """Validate, hash, preserve original bytes on disk, and record metadata in SQLite."""
    get_mission_or_404(db, mission_id)

    safe_name = _sanitize_filename(upload.filename)
    ext = Path(safe_name).suffix.lower()
    allowed = ALLOWED_EXTENSIONS[artifact_type]
    if ext not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported extension '{ext or '(none)'}' for {artifact_type.value} upload. Allowed: {sorted(allowed)}",
        )

    raw_bytes = await upload.read()
    size_bytes = len(raw_bytes)
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty (0 bytes).",
        )
    if size_bytes > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB safety limit.",
        )

    digest = hashlib.sha256(raw_bytes).hexdigest()
    target_dir = settings.upload_dir / mission_id / artifact_type.value
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / f"{uuid4().hex[:12]}_{safe_name}"
    target_path.write_bytes(raw_bytes)

    row = UploadedArtifactORM(
        mission_id=mission_id,
        artifact_type=artifact_type.value,
        filename=safe_name,
        stored_path=str(target_path),
        size_bytes=size_bytes,
        sha256=digest,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_response(row)


def list_uploaded_artifacts(db: Session, mission_id: str) -> list[UploadedArtifactResponse]:
    """Return all uploaded artifacts recorded for a mission."""
    get_mission_or_404(db, mission_id)
    rows = db.scalars(
        select(UploadedArtifactORM)
        .where(UploadedArtifactORM.mission_id == mission_id)
        .order_by(UploadedArtifactORM.created_at.desc())
    ).all()
    return [_to_response(r) for r in rows]


def delete_uploaded_artifact(
    db: Session,
    settings: Settings,
    mission_id: str,
    artifact_id: int,
) -> None:
    """Delete an uploaded artifact record and its local file inside upload_dir."""
    get_mission_or_404(db, mission_id)
    row = db.scalar(
        select(UploadedArtifactORM).where(
            UploadedArtifactORM.id == artifact_id,
            UploadedArtifactORM.mission_id == mission_id,
        )
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Artifact {artifact_id} not found for mission '{mission_id}'.",
        )

    stored = Path(row.stored_path).resolve()
    upload_root = settings.upload_dir.resolve()
    if upload_root in stored.parents and stored.is_file():
        stored.unlink(missing_ok=True)

    db.delete(row)
    db.commit()
