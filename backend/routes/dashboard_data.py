"""Read-only SQLite result retrieval & local mission report generation on PC 1.

Strictly reads verified/stored records without inventing PC 2 or PC 3 outputs.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import DetectionResultORM, RescueRouteORM, StructuralResultORM
from backend.dependencies import get_db
from backend.schemas.common import SourceMode
from backend.schemas.detection import DetectionResultResponse
from backend.schemas.routing import RoutePlanResponse
from backend.schemas.structural import ShoringResponse, StructureAnalysisResponse
from backend.services.mission_service import get_mission_detail, get_mission_or_404

router = APIRouter(tags=["dashboard-data"])


class MissionReportResponse(BaseModel):
    """Structured local mission report compiled strictly from SQLite records."""

    mission_id: str
    generated_at: datetime
    mission: dict[str, Any]
    detection: DetectionResultResponse | None = None
    structural: StructureAnalysisResponse | None = None
    shoring: ShoringResponse | None = None
    routes: RoutePlanResponse | None = None
    markdown: str


@router.get("/detection/results", response_model=DetectionResultResponse)
def get_persisted_detection_result(
    mission_id: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
) -> DetectionResultResponse:
    """Return the latest persisted Life Detection result for a mission."""
    get_mission_or_404(db, mission_id)
    row = db.scalar(
        select(DetectionResultORM)
        .where(DetectionResultORM.mission_id == mission_id)
        .order_by(DetectionResultORM.created_at.desc())
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No Life Detection result stored yet for mission '{mission_id}'.",
        )
    parsed = DetectionResultResponse.model_validate_json(row.payload_json)
    parsed.source_mode = SourceMode.CACHED
    return parsed


@router.get("/structure/results", response_model=StructureAnalysisResponse)
def get_persisted_structure_result(
    mission_id: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
) -> StructureAnalysisResponse:
    """Return the latest persisted Structural Analysis result for a mission."""
    get_mission_or_404(db, mission_id)
    row = db.scalar(
        select(StructuralResultORM)
        .where(StructuralResultORM.mission_id == mission_id)
        .order_by(StructuralResultORM.created_at.desc())
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No Structural Analysis result stored yet for mission '{mission_id}'.",
        )
    parsed = StructureAnalysisResponse.model_validate_json(row.payload_json)
    parsed.source_mode = SourceMode.CACHED
    return parsed


@router.get("/structure/shoring", response_model=ShoringResponse)
def get_persisted_shoring_result(
    mission_id: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
) -> ShoringResponse:
    """Return the latest persisted shoring/FoS evaluation for a mission."""
    get_mission_or_404(db, mission_id)
    row = db.scalar(
        select(StructuralResultORM)
        .where(StructuralResultORM.mission_id == mission_id)
        .order_by(StructuralResultORM.created_at.desc())
    )
    if row is None or not row.shoring_json:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No Shoring evaluation stored yet for mission '{mission_id}'.",
        )
    parsed = ShoringResponse.model_validate_json(row.shoring_json)
    parsed.source_mode = SourceMode.CACHED
    return parsed


@router.get("/reports/{mission_id}", response_model=MissionReportResponse)
def generate_local_mission_report(
    mission_id: str,
    db: Session = Depends(get_db),
) -> MissionReportResponse:
    """Compile a local mission report strictly from persisted SQLite records."""
    mission = get_mission_detail(db, mission_id)
    now = datetime.now(timezone.utc)

    det_row = db.scalar(
        select(DetectionResultORM)
        .where(DetectionResultORM.mission_id == mission_id)
        .order_by(DetectionResultORM.created_at.desc())
    )
    struct_row = db.scalar(
        select(StructuralResultORM)
        .where(StructuralResultORM.mission_id == mission_id)
        .order_by(StructuralResultORM.created_at.desc())
    )
    route_row = db.scalar(
        select(RescueRouteORM)
        .where(RescueRouteORM.mission_id == mission_id)
        .order_by(RescueRouteORM.created_at.desc())
    )

    detection = (
        DetectionResultResponse.model_validate_json(det_row.payload_json)
        if det_row is not None
        else None
    )
    structural = (
        StructureAnalysisResponse.model_validate_json(struct_row.payload_json)
        if struct_row is not None
        else None
    )
    shoring = (
        ShoringResponse.model_validate_json(struct_row.shoring_json)
        if struct_row is not None and struct_row.shoring_json
        else None
    )
    routes = (
        RoutePlanResponse.model_validate_json(route_row.payload_json)
        if route_row is not None
        else None
    )

    lines = [
        f"# SUB-SURFACE Mission Report — {mission.mission_id}",
        "",
        f"**Generated (UTC):** {now.isoformat()}",
        f"**Title:** {mission.title}",
        f"**Location:** {mission.location}",
        f"**Status:** {mission.status.value}",
        f"**Incident Notes:** {mission.incident_notes or 'None recorded'}",
        "",
        "---",
        "",
        "## 1. Life Detection (PC 2)",
    ]
    if detection is None:
        lines.append("- **Status:** UNAVAILABLE (No Life Detection result stored in SQLite)")
    else:
        coords = (
            f"({detection.coordinates.x}, {detection.coordinates.y}, {detection.coordinates.z}) m"
            if detection.coordinates
            else "N/A"
        )
        lines.extend(
            [
                f"- **Detected:** {detection.detected}",
                f"- **Signal Type:** {detection.signal_type.value}",
                f"- **Coordinates:** {coords}",
                f"- **Confidence:** {detection.confidence:.2f}",
                f"- **Uncertainty Radius:** {detection.uncertainty_radius_m} m",
                f"- **Decoy Rejected:** {detection.decoy_rejected}",
                f"- **Synthetic Data:** {detection.synthetic_data}",
            ]
        )

    lines.extend(["", "## 2. Structural Intelligence & Shoring (PC 3)"])
    if structural is None:
        lines.append("- **Status:** UNAVAILABLE (No Structural Analysis result stored in SQLite)")
    else:
        red_count = sum(1 for b in structural.blocks if b.classification.value == "RED")
        amber_count = sum(1 for b in structural.blocks if b.classification.value == "AMBER")
        green_count = sum(1 for b in structural.blocks if b.classification.value == "GREEN")
        keystones = [b.block_id for b in structural.blocks if b.keystone]
        lines.extend(
            [
                f"- **Blocks Analyzed:** {len(structural.blocks)} (RED: {red_count}, AMBER: {amber_count}, GREEN: {green_count})",
                f"- **Keystones (> 5 cm displacement):** {', '.join(keystones) if keystones else 'None identified'}",
                f"- **Incomplete Geometry:** {structural.incomplete_geometry}",
                f"- **Method:** {structural.calculation_method}",
                *[
                    f"  - `{b.block_id}`: {b.classification.value} | disp={b.displacement_cm if b.displacement_cm is not None else 'N/A'} cm | keystone={b.keystone}"
                    for b in structural.blocks
                ],
            ]
        )
    if shoring is not None:
        lines.extend(
            [
                f"- **Factor of Safety (FoS):** {shoring.factor_of_safety:.2f} (Load: {shoring.load_kg} kg, Meets >= 2.0: {shoring.meets_target_fos})",
                f"- **Shoring Recommended:** {shoring.recommended}",
            ]
        )

    lines.extend(["", "## 3. Rescue Path Planning (PC 1)"])
    if routes is None or not routes.routes:
        lines.append("- **Status:** UNAVAILABLE (No route planned yet)")
    else:
        for r in routes.routes:
            lines.extend(
                [
                    f"- **{r.route_id}** (Entry: {r.entry_hole_id}): Length {r.total_length_m} m | Risk: {r.risk_level} | Uncertain Geometry: {r.uncertain_geometry} | Shoring Required: {r.shoring_required}",
                ]
            )

    lines.extend(
        [
            "",
            "---",
            "_Operational Disclaimer: SUB-SURFACE is a decision-support prototype. Missing data is never safe, and GREEN simulation outputs do not independently authorize physical rubble removal._",
        ]
    )

    return MissionReportResponse(
        mission_id=mission.mission_id,
        generated_at=now,
        mission=mission.model_dump(mode="json"),
        detection=detection,
        structural=structural,
        shoring=shoring,
        routes=routes,
        markdown="\n".join(lines),
    )
