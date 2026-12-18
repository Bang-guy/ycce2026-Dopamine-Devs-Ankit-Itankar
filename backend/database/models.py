"""SQLite ORM models for missions, devices, engine results, routes, and uploads."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.db import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MissionORM(Base):
    """Persistent disaster rescue mission."""

    __tablename__ = "missions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    incident_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="CREATED", nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now, nullable=False
    )

    devices: Mapped[list[DeviceORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    detection_results: Mapped[list[DetectionResultORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    structural_results: Mapped[list[StructuralResultORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    routes: Mapped[list[RescueRouteORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    uploads: Mapped[list[UploadedArtifactORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    stage_events: Mapped[list[MissionStageEventORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    triage_results: Mapped[list[TriageResultORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    outcomes: Mapped[list[RescueOutcomeORM]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )


class DeviceORM(Base):
    """Connected desktop/tablet/Android client tracked per mission."""

    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    device_id: Mapped[str] = mapped_column(String(64), nullable=False)
    device_name: Mapped[str] = mapped_column(String(120), nullable=False)
    platform: Mapped[str] = mapped_column(String(64), default="unknown", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="connected", nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="devices")


class DetectionResultORM(Base):
    """Persisted output from PC 2 Life Detection Engine (or mock)."""

    __tablename__ = "detection_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_mode: Mapped[str] = mapped_column(String(16), default="mock", nullable=False)
    synthetic_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="detection_results")


class StructuralResultORM(Base):
    """Persisted output from PC 3 Structural Intelligence Engine (or mock)."""

    __tablename__ = "structural_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_mode: Mapped[str] = mapped_column(String(16), default="mock", nullable=False)
    synthetic_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    shoring_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="structural_results")


class RescueRouteORM(Base):
    """Persisted 3D candidate rescue route plans."""

    __tablename__ = "rescue_routes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="routes")


class UploadedArtifactORM(Base):
    """Local file metadata for preserved sensor waveforms and 3D rubble scenes."""

    __tablename__ = "uploaded_artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    artifact_type: Mapped[str] = mapped_column(String(32), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="uploads")


class MissionStageEventORM(Base):
    """Append-only stage execution log keyed by mission_id across Stages 1-8."""

    __tablename__ = "mission_stage_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    stage_name: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(48), default="COMPLETED", nullable=False)
    data_source: Mapped[str] = mapped_column(String(16), default="simulated", nullable=False)
    units_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    uncertainty_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="stage_events")


class TriageResultORM(Base):
    """Persisted Stage 1 macro-triage priority heatmap per mission."""

    __tablename__ = "triage_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    data_source: Mapped[str] = mapped_column(String(16), default="simulated", nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="triage_results")


class RescueOutcomeORM(Base):
    """Persisted Stage 8 simulated post-rescue feedback entry."""

    __tablename__ = "rescue_outcomes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("missions.mission_id", ondelete="CASCADE"), index=True, nullable=False
    )
    data_source: Mapped[str] = mapped_column(String(16), default="simulated", nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    mission: Mapped[MissionORM] = relationship(back_populates="outcomes")
