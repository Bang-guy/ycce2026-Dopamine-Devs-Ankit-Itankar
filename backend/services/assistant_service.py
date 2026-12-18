"""Deterministic read-only Advisory AI Q&A grounded in SQLite mission data and local docs.

Strict AI Safety Rules:
- Never invents FoS values, detection coordinates, or safety certifications.
- Never declares a block safe for physical removal or confirms a living person.
- Explicitly communicates when verified mission records are unavailable.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import BASE_DIR
from backend.database.models import DetectionResultORM, RescueRouteORM, StructuralResultORM
from backend.schemas.assistant import (
    AssistantCitation,
    AssistantQueryRequest,
    AssistantQueryResponse,
)
from backend.schemas.common import SourceMode
from backend.schemas.detection import DetectionResultResponse
from backend.schemas.routing import RoutePlanResponse
from backend.schemas.structural import ShoringResponse, StructureAnalysisResponse
from backend.services.mission_service import get_mission_detail

LOCAL_SOP_DOCS = [
    BASE_DIR / "engines" / "structural" / "README.md",
    BASE_DIR / "docs" / "setup.md",
    BASE_DIR / "PC1_STRUCTURAL_INTEGRATION.md",
]


def _search_local_docs(question: str, limit: int = 2) -> list[AssistantCitation]:
    """Retrieve matching local markdown excerpts by keyword overlap."""
    tokens = {
        t
        for t in re.findall(r"[a-z0-9_]{3,}", question.lower())
        if t not in {"what", "why", "the", "are", "for", "with", "this", "that"}
    }
    if not tokens:
        return []

    scored: list[tuple[int, str, str]] = []
    for doc_path in LOCAL_SOP_DOCS:
        if not doc_path.is_file():
            continue
        text = doc_path.read_text(encoding="utf-8", errors="ignore")
        for para in text.split("\n\n"):
            clean = para.strip()
            if len(clean) < 25:
                continue
            lower = clean.lower()
            hits = sum(1 for tok in tokens if tok in lower)
            if hits > 0:
                scored.append((hits, doc_path.name, clean[:260]))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        AssistantCitation(source_type="local_doc", reference=name, excerpt=excerpt)
        for _, name, excerpt in scored[:limit]
    ]


def answer_mission_question(
    db: Session,
    payload: AssistantQueryRequest,
) -> AssistantQueryResponse:
    """Answer operator questions strictly from verified SQLite records and local docs."""
    mission = get_mission_detail(db, payload.mission_id)
    q = payload.question.strip()
    q_lower = q.lower()

    det_row = db.scalar(
        select(DetectionResultORM)
        .where(DetectionResultORM.mission_id == payload.mission_id)
        .order_by(DetectionResultORM.created_at.desc())
    )
    struct_row = db.scalar(
        select(StructuralResultORM)
        .where(StructuralResultORM.mission_id == payload.mission_id)
        .order_by(StructuralResultORM.created_at.desc())
    )
    route_row = db.scalar(
        select(RescueRouteORM)
        .where(RescueRouteORM.mission_id == payload.mission_id)
        .order_by(RescueRouteORM.created_at.desc())
    )

    detection = (
        DetectionResultResponse.model_validate_json(det_row.payload_json)
        if det_row is not None
        else None
    )
    structure = (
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

    citations: list[AssistantCitation] = []
    missing_parts: list[str] = []
    answer_parts: list[str] = []

    # 1. Specific block lookup (e.g., B01, B04, B12)
    block_match = re.search(r"\b(B\d{1,3})\b", q, re.IGNORECASE)
    if block_match:
        bid = block_match.group(1).upper()
        if structure is None:
            missing_parts.append("structural_analysis")
            answer_parts.append(
                f"Information unavailable for block {bid}: no structural analysis is stored for {mission.mission_id} yet."
            )
        else:
            blk = next((b for b in structure.blocks if b.block_id.upper() == bid), None)
            if blk is None:
                answer_parts.append(
                    f"Block {bid} does not exist in stored structural results for {mission.mission_id}."
                )
            else:
                disp = (
                    f"{blk.displacement_cm:.2f} cm"
                    if blk.displacement_cm is not None
                    else "not computed (N/A)"
                )
                defects_str = (
                    ", ".join(f"{d.type} ({d.severity})" for d in blk.defects)
                    if blk.defects
                    else "none"
                )
                answer_parts.append(
                    f"Block {blk.block_id} is classified as {blk.classification.value} "
                    f"(keystone={blk.keystone}, displacement={disp}, defects={defects_str}). "
                    f"Reason: {blk.notes}"
                )
                citations.append(
                    AssistantCitation(
                        source_type="sqlite_structural",
                        reference=f"{mission.mission_id}:{blk.block_id}",
                        excerpt=f"{blk.classification.value} — {blk.notes}",
                    )
                )

    # 2. Life detection / waveform / victim inquiry
    if any(k in q_lower for k in ("life", "victim", "signal", "waveform", "decoy", "pc 2", "pc2")):
        if detection is None:
            missing_parts.append("life_detection")
            answer_parts.append(
                f"Life Detection (PC 2) data is unavailable for {mission.mission_id} because PC 2 is not integrated yet."
            )
        else:
            coords = (
                f"({detection.coordinates.x}, {detection.coordinates.y}, {detection.coordinates.z}) m"
                if detection.coordinates
                else "unavailable"
            )
            answer_parts.append(
                f"Life Detection recorded signal_type={detection.signal_type.value}, "
                f"detected={detection.detected}, coordinates={coords}, confidence={detection.confidence:.2f}, "
                f"decoy_rejected={detection.decoy_rejected}."
            )
            citations.append(
                AssistantCitation(
                    source_type="sqlite_detection",
                    reference=mission.mission_id,
                    excerpt=f"signal_type={detection.signal_type.value}, confidence={detection.confidence:.2f}",
                )
            )

    # 3. Shoring / Factor of Safety inquiry
    if any(k in q_lower for k in ("shoring", "fos", "factor of safety", "200", "prop")):
        if shoring is None:
            missing_parts.append("shoring")
            answer_parts.append(
                f"No shoring or 200 kg Factor of Safety evaluation is stored for {mission.mission_id} yet."
            )
        else:
            answer_parts.append(
                f"Shoring evaluation for {mission.mission_id}: FoS={shoring.factor_of_safety:.2f} "
                f"under {shoring.load_kg:.1f} kg load (meets target >= 2.0: {shoring.meets_target_fos}, "
                f"recommended={shoring.recommended}). Method: {shoring.calculation_method}."
            )
            citations.append(
                AssistantCitation(
                    source_type="sqlite_shoring",
                    reference=mission.mission_id,
                    excerpt=f"FoS={shoring.factor_of_safety:.2f}, load_kg={shoring.load_kg}",
                )
            )

    # 4. Incomplete / AMBER blocks or general mission summary
    if not answer_parts or any(
        k in q_lower for k in ("summary", "summarize", "incomplete", "amber", "red", "route", "status")
    ):
        amber_ids = (
            [b.block_id for b in structure.blocks if b.classification.value == "AMBER"]
            if structure
            else []
        )
        red_ids = (
            [b.block_id for b in structure.blocks if b.classification.value == "RED"]
            if structure
            else []
        )
        summary_bits = [
            f"Mission {mission.mission_id} ('{mission.title}' at {mission.location}) has status {mission.status.value}."
        ]
        if structure is None:
            missing_parts.append("structural_analysis")
            summary_bits.append("Structural analysis: unavailable.")
        else:
            summary_bits.append(
                f"Structural blocks ({len(structure.blocks)}): RED={red_ids or 'none'}, "
                f"AMBER/incomplete={amber_ids or 'none'}, incomplete_geometry={structure.incomplete_geometry}."
            )
            citations.append(
                AssistantCitation(
                    source_type="sqlite_structural",
                    reference=mission.mission_id,
                    excerpt=f"method={structure.calculation_method}",
                )
            )
        if routes and routes.routes:
            r0 = routes.routes[0]
            summary_bits.append(
                f"Latest route {r0.route_id} (entry {r0.entry_hole_id}): {r0.total_length_m} m, risk={r0.risk_level}."
            )
        else:
            summary_bits.append("Rescue routes: none planned yet.")
        answer_parts.append(" ".join(summary_bits))

    citations.extend(_search_local_docs(q))
    missing_str: Optional[str] = (
        ", ".join(sorted(set(missing_parts))) if missing_parts else None
    )

    return AssistantQueryResponse(
        mission_id=mission.mission_id,
        source_mode=SourceMode.CACHED,
        synthetic_data=bool(structure.synthetic_data) if structure else False,
        warnings=(
            ["Advisory output only; never authorizes physical block removal."]
        ),
        answer=" ".join(answer_parts),
        llm_backend="deterministic-sqlite-rag",
        citations=citations,
        missing_data=missing_str,
    )
