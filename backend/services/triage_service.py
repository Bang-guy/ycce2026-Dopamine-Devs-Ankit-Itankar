"""Stage 1 rule-based Macro Triage heuristic service.

Prioritizes structural zones (voids, lean-to slabs, stairwells, building cores)
for sensor deployment. NEVER claims or infers human presence.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import TriageResultORM, UploadedArtifactORM
from backend.schemas.common import MissionStageName, SourceMode
from backend.schemas.mission_loop import (
    TriageAnalyzeRequest,
    TriageAnalyzeResponse,
    ZoneInput,
    ZonePriority,
)
from backend.services.mission_service import get_mission_or_404
from backend.services.stage_tracker import record_stage_event

FEATURE_WEIGHTS: dict[str, tuple[float, str]] = {
    "void": (30.0, "Open survival void pocket (+30)"),
    "stairwell": (25.0, "Reinforced stairwell shelter corridor (+25)"),
    "lean_to_slab": (25.0, "Lean-to slab triangular void geometry (+25)"),
    "building_core": (20.0, "Central building structural core (+20)"),
    "pancake_collapse": (15.0, "Layered slab void potential (+15)"),
    "basement": (12.0, "Sub-grade protected enclosure (+12)"),
}

ACCESS_ADJUSTMENT: dict[str, float] = {
    "easy": 5.0,
    "moderate": 2.0,
    "difficult": 0.0,
    "blocked": -5.0,
}

DEFAULT_TEMPLATE_ZONES = [
    ZoneInput(
        zone_id="ZONE_A",
        label="North Stairwell & Lean-To",
        features=["stairwell", "lean_to_slab", "void"],
        floors_above=3,
        accessibility="moderate",
        row=0,
        col=0,
    ),
    ZoneInput(
        zone_id="ZONE_B",
        label="Central Elevator / Core",
        features=["building_core", "void"],
        floors_above=4,
        accessibility="difficult",
        row=0,
        col=1,
    ),
    ZoneInput(
        zone_id="ZONE_C",
        label="South Pancake Bay",
        features=["pancake_collapse"],
        floors_above=2,
        accessibility="moderate",
        row=1,
        col=0,
    ),
    ZoneInput(
        zone_id="ZONE_D",
        label="West Perimeter Ramp",
        features=["basement"],
        floors_above=1,
        accessibility="easy",
        row=1,
        col=1,
    ),
]


def score_zone(zone: ZoneInput) -> ZonePriority:
    """Apply transparent rule-based structural void scoring without human claims."""
    score = 10.0
    reasons: list[str] = ["Baseline structural search sector (+10)"]

    seen: set[str] = set()
    for raw_feat in zone.features:
        key = raw_feat.strip().lower()
        if key in seen:
            continue
        seen.add(key)
        if key in FEATURE_WEIGHTS:
            pts, desc = FEATURE_WEIGHTS[key]
            score += pts
            reasons.append(desc)

    floor_pts = min(10.0, zone.floors_above * 2.0)
    if floor_pts > 0:
        score += floor_pts
        reasons.append(f"Overburden structural depth ({zone.floors_above} floors, +{floor_pts:.0f})")

    acc_pts = ACCESS_ADJUSTMENT.get(zone.accessibility, 0.0)
    if acc_pts != 0.0:
        score += acc_pts
        reasons.append(f"Responder access '{zone.accessibility}' ({acc_pts:+.0f})")

    bounded = round(max(0.0, min(100.0, score)), 1)
    tier = "HIGH" if bounded >= 70.0 else "MEDIUM" if bounded >= 40.0 else "LOW"
    return ZonePriority(
        zone_id=zone.zone_id,
        label=zone.label,
        priority_score=bounded,
        priority_tier=tier,
        reasons=reasons,
        row=zone.row,
        col=zone.col,
    )


def analyze_triage(db: Session, payload: TriageAnalyzeRequest) -> TriageAnalyzeResponse:
    """Run Stage 1 Macro Triage scoring, persist to SQLite, and append to mission stage log."""
    get_mission_or_404(db, payload.mission_id)

    artifact_filename: Optional[str] = None
    zones_input = list(payload.zones)
    if payload.artifact_id is not None:
        art = db.scalar(
            select(UploadedArtifactORM).where(
                UploadedArtifactORM.id == payload.artifact_id,
                UploadedArtifactORM.mission_id == payload.mission_id,
                UploadedArtifactORM.artifact_type == "sitemap",
            )
        )
        if art is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Uploaded sitemap/drone artifact {payload.artifact_id} not found for mission '{payload.mission_id}'.",
            )
        artifact_filename = art.filename
        art_path = Path(art.stored_path)
        if art_path.is_file() and art_path.suffix.lower() in (".json", ".geojson") and not zones_input:
            try:
                parsed = json.loads(art_path.read_text(encoding="utf-8"))
                if isinstance(parsed, dict) and isinstance(parsed.get("zones"), list):
                    zones_input = [ZoneInput.model_validate(z) for z in parsed["zones"]]
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Invalid site-map JSON zone schema: {exc}",
                ) from exc

    warnings: list[str] = [
        "Stage 1 produces structural void priorities ONLY — never present high priority as 'people are here'."
    ]
    if not zones_input:
        zones_input = DEFAULT_TEMPLATE_ZONES
        warnings.append("Using default 4-zone building grid template; customize zone tags for site-specific triage.")

    scored = sorted((score_zone(z) for z in zones_input), key=lambda z: z.priority_score, reverse=True)
    response = TriageAnalyzeResponse(
        mission_id=payload.mission_id,
        stage=MissionStageName.STAGE_1_MACRO_TRIAGE,
        source_mode=SourceMode.LIVE,
        data_source=payload.data_source,
        synthetic_data=payload.data_source == "simulated",
        units={"score": "0-100_priority_heuristic"},
        warnings=warnings,
        artifact_id=payload.artifact_id,
        artifact_filename=artifact_filename,
        zones=scored,
    )

    db.add(
        TriageResultORM(
            mission_id=payload.mission_id,
            data_source=payload.data_source,
            payload_json=response.model_dump_json(),
        )
    )
    db.commit()

    top = scored[0] if scored else None
    record_stage_event(
        db,
        mission_id=payload.mission_id,
        stage=MissionStageName.STAGE_1_MACRO_TRIAGE,
        status="PRIORITIZED",
        units={"score": "0-100_priority_heuristic"},
        confidence_or_uncertainty={"heuristic_only": True, "confidence": None},
        data_source=payload.data_source,
        summary=(
            f"Macro triage ranked {len(scored)} zones; top zone={top.zone_id} ({top.priority_score:.1f}/100, heuristic only)."
            if top
            else "Macro triage completed (0 zones)."
        ),
        payload={"zones": [z.model_dump() for z in scored], "artifact_filename": artifact_filename},
    )
    return response


def get_latest_triage(db: Session, mission_id: str) -> TriageAnalyzeResponse:
    """Return latest persisted Stage 1 Macro Triage result for a mission."""
    get_mission_or_404(db, mission_id)
    row = db.scalar(
        select(TriageResultORM)
        .where(TriageResultORM.mission_id == mission_id)
        .order_by(TriageResultORM.created_at.desc())
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No Stage 1 Macro Triage result recorded yet for mission '{mission_id}'.",
        )
    parsed = TriageAnalyzeResponse.model_validate_json(row.payload_json)
    parsed.source_mode = SourceMode.CACHED
    return parsed
