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

from backend.database.models import (
    DetectionResultORM,
    MissionStageEventORM,
    RescueRouteORM,
    StructuralResultORM,
    TriageResultORM,
)
from backend.dependencies import get_db
from backend.schemas.common import MissionStageName, SourceMode
from backend.schemas.detection import DetectionResultResponse
from backend.schemas.mission_loop import (
    OutcomeSummaryResponse,
    TriageAnalyzeResponse,
)
from backend.schemas.routing import RoutePlanResponse
from backend.schemas.structural import (
    RemovalPlanResponse,
    ShoringResponse,
    StructureAnalysisResponse,
)
from backend.services.mission_service import get_mission_detail, get_mission_or_404
from backend.services.outcome_service import get_outcome_summary
from backend.services.stage_tracker import record_stage_event

router = APIRouter(tags=["dashboard-data"])


class MissionReportResponse(BaseModel):
    """Structured Stage 7 local mission report compiled strictly from SQLite records."""

    mission_id: str
    generated_at: datetime
    mission: dict[str, Any]
    triage: TriageAnalyzeResponse | None = None
    detection: DetectionResultResponse | None = None
    structural: StructureAnalysisResponse | None = None
    shoring: ShoringResponse | None = None
    removal_plan: RemovalPlanResponse | None = None
    routes: RoutePlanResponse | None = None
    outcomes: OutcomeSummaryResponse | None = None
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

    triage_row = db.scalar(
        select(TriageResultORM)
        .where(TriageResultORM.mission_id == mission_id)
        .order_by(TriageResultORM.created_at.desc())
    )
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
    outcomes = get_outcome_summary(db, mission_id)
    removal_row = db.scalar(
        select(MissionStageEventORM)
        .where(
            MissionStageEventORM.mission_id == mission_id,
            MissionStageEventORM.stage_name == MissionStageName.STAGE_6_EXTRACTION_PLAN.value,
            MissionStageEventORM.status == "SEQUENCE_COMPUTED",
        )
        .order_by(MissionStageEventORM.id.desc())
    )

    triage = (
        TriageAnalyzeResponse.model_validate_json(triage_row.payload_json)
        if triage_row is not None
        else None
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
    removal_plan = (
        RemovalPlanResponse.model_validate_json(removal_row.payload_json)
        if removal_row is not None
        else None
    )
    routes = (
        RoutePlanResponse.model_validate_json(route_row.payload_json)
        if route_row is not None
        else None
    )

    lines = [
        f"# SUB-SURFACE Stage 7 Mission Report — {mission.mission_id}",
        "",
        f"**Generated (UTC):** {now.isoformat()}",
        f"**Title:** {mission.title}",
        f"**Location:** {mission.location}",
        f"**Status:** {mission.status.value}",
        f"**Completed Loop Stages:** {', '.join(mission.completed_stages) or 'None recorded'}",
        f"**Incident Notes:** {mission.incident_notes or 'None recorded'}",
        "",
        "---",
        "",
        "## Stage 1 — Macro Triage (Priority Heuristic Only)",
    ]
    if triage is None or not triage.zones:
        lines.append("- **Status:** NOT RECORDED")
    else:
        for z in triage.zones:
            lines.append(
                f"- `{z.zone_id}` ({z.label}): Priority {z.priority_score:.1f}/100 [{z.priority_tier}] — {', '.join(z.reasons)}"
            )

    lines.extend(["", "## Stages 3 & 4 — Sensor Survey & 3D Localization (PC 2)"])
    if detection is None:
        lines.append("- **Status:** UNAVAILABLE (No Life Detection result stored in SQLite)")
    else:
        coords = (
            f"({detection.coordinates.x:.2f}, {detection.coordinates.y:.2f}, {detection.coordinates.z:.2f}) m"
            if detection.coordinates
            else "N/A"
        )
        ellipsoid = (
            f"(±{detection.uncertainty_ellipsoid_m.x:.2f}, ±{detection.uncertainty_ellipsoid_m.y:.2f}, ±{detection.uncertainty_ellipsoid_m.z:.2f}) m"
            if detection.uncertainty_ellipsoid_m
            else f"±{detection.uncertainty_radius_m} m"
        )
        conf_str = (
            f"{detection.confidence:.2f}"
            if detection.confidence is not None
            else "Uncalibrated (N/A)"
        )
        lines.extend(
            [
                f"- **Zone / Clearance:** {detection.zone_id or 'Unspecified'} | **{detection.zone_clearance}**",
                f"- **Survey Status:** {detection.survey_status.value}",
                f"- **Signal Type:** {detection.signal_type.value}",
                f"- **Coordinates:** {coords}",
                f"- **Uncertainty Ellipsoid:** {ellipsoid}",
                f"- **Confidence:** {conf_str}",
                f"- **Decoy Rejected:** {detection.decoy_rejected}",
                f"- **Data Source:** {detection.data_source} (synthetic={detection.synthetic_data})",
            ]
        )

    lines.extend(["", "## Stages 2 & 5 — Structural Classifications & Victim-Context Re-Analysis (PC 3)"])
    if structural is None:
        lines.append("- **Status:** UNAVAILABLE (No Structural Analysis result stored in SQLite)")
    else:
        red_count = sum(1 for b in structural.blocks if b.classification.value == "RED")
        amber_count = sum(1 for b in structural.blocks if b.classification.value == "AMBER")
        green_count = sum(1 for b in structural.blocks if b.classification.value == "GREEN")
        keystones = [b.block_id for b in structural.blocks if b.keystone]
        lines.extend(
            [
                f"- **Stage Mode:** {structural.stage.value if structural.stage else 'STAGE_2_PRECHECK'}",
                f"- **Blocks Analyzed:** {len(structural.blocks)} (RED: {red_count}, AMBER: {amber_count}, GREEN: {green_count})",
                f"- **Safe Sensor Zones (GREEN):** {', '.join(structural.safe_sensor_zones) if structural.safe_sensor_zones else 'None verified'}",
                f"- **Keystones (> 5 cm displacement):** {', '.join(keystones) if keystones else 'None identified'}",
                f"- **Stage 5 Victim-Context Reclassified:** {', '.join(structural.reclassified_keystones) if structural.reclassified_keystones else 'None'}",
                f"- **Incomplete Geometry:** {structural.incomplete_geometry}",
                f"- **Method:** {structural.calculation_method}",
                *[
                    f"  - `{b.block_id}`: {b.classification.value} | disp={b.displacement_cm if b.displacement_cm is not None else 'N/A'} cm | keystone={b.keystone}"
                    for b in structural.blocks
                ],
            ]
        )

    lines.extend(["", "## Stage 6 — Extraction Route, Block Removal Sequence & FoS Before/After"])
    if shoring is not None:
        fos_before_str = f"{shoring.fos_before:.3f}" if shoring.fos_before is not None else "N/A"
        fos_after_str = f"{shoring.fos_after:.3f}" if shoring.fos_after is not None else f"{shoring.factor_of_safety:.3f}"
        lines.extend(
            [
                f"- **Shoring FoS (Before -> After):** {fos_before_str} -> {fos_after_str} (Load: {shoring.load_kg} kg, Meets >= 2.0: {shoring.meets_target_fos})",
                f"- **Shoring Recommended:** {shoring.recommended}",
            ]
        )
    if removal_plan is not None:
        lines.append(
            f"- **Computed Removal Sequence:** {', '.join(removal_plan.recommended_removal_order) or 'None safely removable'} "
            f"(Scene FoS Before: {removal_plan.fos_before} -> After: {removal_plan.fos_after})"
        )
        for step in removal_plan.steps:
            disp_str = f"{step.max_displacement_after_cm:.2f} cm" if step.max_displacement_after_cm is not None else "N/A"
            lines.append(
                f"  - Step #{step.step} `{step.removed_block_id}` -> {step.status} | disp={disp_str} | FoS {step.fos_before_step} -> {step.fos_after_step}"
            )
    if routes is None or not routes.routes:
        lines.append("- **Route Status:** UNAVAILABLE (No route planned yet)")
    else:
        for r in routes.routes:
            lines.append(
                f"- **{r.route_id}** (Entry: {r.entry_hole_id}): Length {r.total_length_m} m | Risk: {r.risk_level} | Uncertain Geometry: {r.uncertain_geometry} | Shoring Required: {r.shoring_required}"
            )

    lines.extend(["", "## Stage 8 — Outcome Feedback & Metrics (SIMULATED)"])
    if not outcomes.entries:
        lines.append("- **Status:** No outcome feedback entries recorded yet.")
    else:
        m = outcomes.metrics
        lines.extend(
            [
                f"- **Data Label:** {outcomes.simulated_notice}",
                f"- **Entries:** {len(outcomes.entries)} | People Rescued: {m.people_rescued}",
                f"- **Correct:** {m.correct_detections} | **Wrong/False Alarms:** {m.false_alarms} | **Missed:** {m.missed_detections}",
                f"- **Precision:** {m.precision if m.precision is not None else 'N/A'} | **Recall:** {m.recall if m.recall is not None else 'N/A'} | **Mean Localization Error:** {m.mean_localization_error_m if m.mean_localization_error_m is not None else 'N/A'} m",
            ]
        )

    lines.extend(
        [
            "",
            "---",
            "_Operational Disclaimer: SUB-SURFACE is a decision-support prototype. Missing data is never safe, FoS/keystone estimates are not authorization to remove debris, and hackathon outcome metrics are SIMULATED._",
        ]
    )

    last_stage_row = db.scalar(
        select(MissionStageEventORM)
        .where(MissionStageEventORM.mission_id == mission_id)
        .order_by(MissionStageEventORM.id.desc())
    )
    if last_stage_row is None or last_stage_row.stage_name != MissionStageName.STAGE_7_MISSION_REPORT.value:
        record_stage_event(
            db,
            mission_id=mission_id,
            stage=MissionStageName.STAGE_7_MISSION_REPORT,
            status="REPORT_GENERATED",
            units={},
            confidence_or_uncertainty={},
            data_source="simulated",
            summary=f"Stage 7 deterministic mission report generated for {mission_id}.",
            payload={"generated_at": now.isoformat()},
        )

    return MissionReportResponse(
        mission_id=mission.mission_id,
        generated_at=now,
        mission=mission.model_dump(mode="json"),
        triage=triage,
        detection=detection,
        structural=structural,
        shoring=shoring,
        removal_plan=removal_plan,
        routes=routes,
        outcomes=outcomes,
        markdown="\n".join(lines),
    )
