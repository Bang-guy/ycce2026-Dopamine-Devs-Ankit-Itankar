"""3D grid A* Rescue Planning Engine owned by PC 1.

Computes candidate entry-to-victim waypoints while treating RED structural blocks
as strict no-go obstacles, penalizing AMBER uncertain zones, and flagging incomplete
structural geometry honestly.
"""

from __future__ import annotations

import heapq
import json
import math
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import DetectionResultORM, RescueRouteORM, StructuralResultORM
from backend.schemas.common import MissionStageName, Point3D, SourceMode
from backend.schemas.detection import DetectionResultResponse
from backend.schemas.routing import RescueRoute, RoutePlanRequest, RoutePlanResponse
from backend.schemas.structural import (
    BlockClassification,
    RubbleBlock,
    ShoringResponse,
    StructureAnalysisResponse,
)
from backend.services.mission_service import get_mission_or_404
from backend.services.stage_tracker import record_stage_event

VOXEL_STEP_M = 0.5
GRID_PADDING_M = 2.0


def _distance(a: Point3D, b: Point3D) -> float:
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def _point_in_block(pt: Point3D, block: RubbleBlock, margin: float) -> bool:
    half_w = block.dimensions.width / 2.0 + margin
    half_d = block.dimensions.depth / 2.0 + margin
    half_h = block.dimensions.height / 2.0 + margin
    return (
        abs(pt.x - block.center.x) <= half_w
        and abs(pt.y - block.center.y) <= half_d
        and abs(pt.z - block.center.z) <= half_h
    )


def _to_voxel(pt: Point3D) -> tuple[int, int, int]:
    return (
        round(pt.x / VOXEL_STEP_M),
        round(pt.y / VOXEL_STEP_M),
        round(pt.z / VOXEL_STEP_M),
    )


def _from_voxel(v: tuple[int, int, int]) -> Point3D:
    return Point3D(
        x=round(v[0] * VOXEL_STEP_M, 3),
        y=round(v[1] * VOXEL_STEP_M, 3),
        z=round(v[2] * VOXEL_STEP_M, 3),
    )


def _astar_3d(
    start: Point3D,
    goal: Point3D,
    blocks: list[RubbleBlock],
    clearance_m: float,
) -> tuple[list[Point3D], list[str], list[str]]:
    """Run 3D 6-connected A* avoiding RED blocks and penalizing AMBER zones."""
    start_v = _to_voxel(start)
    goal_v = _to_voxel(goal)

    min_x = min(start_v[0], goal_v[0]) - round(GRID_PADDING_M / VOXEL_STEP_M)
    max_x = max(start_v[0], goal_v[0]) + round(GRID_PADDING_M / VOXEL_STEP_M)
    min_y = min(start_v[1], goal_v[1]) - round(GRID_PADDING_M / VOXEL_STEP_M)
    max_y = max(start_v[1], goal_v[1]) + round(GRID_PADDING_M / VOXEL_STEP_M)
    min_z = min(start_v[2], goal_v[2]) - round(GRID_PADDING_M / VOXEL_STEP_M)
    max_z = max(start_v[2], goal_v[2]) + round(GRID_PADDING_M / VOXEL_STEP_M)

    red_blocks = [b for b in blocks if b.classification == BlockClassification.RED]
    amber_blocks = [b for b in blocks if b.classification == BlockClassification.AMBER]

    # Expand search bounds slightly around RED blocks if they sit near the corridor
    for blk in red_blocks:
        bv = _to_voxel(blk.center)
        min_x = min(min_x, bv[0] - 4)
        max_x = max(max_x, bv[0] + 4)
        min_y = min(min_y, bv[1] - 4)
        max_y = max(max_y, bv[1] + 4)
        min_z = min(min_z, bv[2] - 4)
        max_z = max(max_z, bv[2] + 4)

    neighbors = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    open_heap: list[tuple[float, tuple[int, int, int]]] = [(0.0, start_v)]
    came_from: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    g_score: dict[tuple[int, int, int], float] = {start_v: 0.0}
    closed: set[tuple[int, int, int]] = set()

    def heuristic(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
        return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) * VOXEL_STEP_M

    max_iterations = 8000
    iterations = 0
    found = False

    while open_heap and iterations < max_iterations:
        iterations += 1
        _, current = heapq.heappop(open_heap)
        if current == goal_v:
            found = True
            break
        if current in closed:
            continue
        closed.add(current)

        for dx, dy, dz in neighbors:
            nxt = (current[0] + dx, current[1] + dy, current[2] + dz)
            if not (min_x <= nxt[0] <= max_x and min_y <= nxt[1] <= max_y and min_z <= nxt[2] <= max_z):
                continue
            if nxt in closed:
                continue

            pt = _from_voxel(nxt)
            if nxt != goal_v and any(_point_in_block(pt, rb, clearance_m) for rb in red_blocks):
                continue

            amber_penalty = 2.5 if any(_point_in_block(pt, ab, clearance_m * 0.5) for ab in amber_blocks) else 0.0
            tentative_g = g_score[current] + VOXEL_STEP_M + amber_penalty
            if tentative_g < g_score.get(nxt, float("inf")):
                came_from[nxt] = current
                g_score[nxt] = tentative_g
                f = tentative_g + heuristic(nxt, goal_v)
                heapq.heappush(open_heap, (f, nxt))

    if not found:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No safe path found that avoids all RED structural blocks within clearance bounds.",
        )

    raw_path: list[tuple[int, int, int]] = []
    cur = goal_v
    while cur in came_from:
        raw_path.append(cur)
        cur = came_from[cur]
    raw_path.append(start_v)
    raw_path.reverse()

    waypoints = [start] + [_from_voxel(v) for v in raw_path[1:-1]] + [goal]
    amber_crossed = sorted(
        {
            ab.block_id
            for ab in amber_blocks
            if any(_point_in_block(wp, ab, clearance_m * 0.5) for wp in waypoints)
        }
    )
    avoided_red = [rb.block_id for rb in red_blocks]
    return waypoints, avoided_red, amber_crossed


def plan_and_store_route(db: Session, payload: RoutePlanRequest) -> RoutePlanResponse:
    """Plan a 3D rescue route from entry hole to target using stored mission data."""
    get_mission_or_404(db, payload.mission_id)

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

    target = payload.target
    if target is None and det_row is not None:
        det_data = DetectionResultResponse.model_validate_json(det_row.payload_json)
        target = det_data.coordinates

    if target is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target coordinates are required (no persisted Life Detection coordinates exist for this mission).",
        )

    blocks: list[RubbleBlock] = []
    warnings: list[str] = []
    incomplete_geometry = True
    start_point = Point3D(x=0.0, y=0.0, z=0.0)
    entry_hole_id = payload.entry_hole_id or "SURFACE_ORIGIN"
    shoring_required = False

    if struct_row is not None:
        struct_data = StructureAnalysisResponse.model_validate_json(struct_row.payload_json)
        blocks = struct_data.blocks
        incomplete_geometry = struct_data.incomplete_geometry or len(blocks) == 0
        if struct_data.entry_holes:
            chosen = next(
                (h for h in struct_data.entry_holes if h.hole_id == payload.entry_hole_id),
                struct_data.entry_holes[0],
            )
            entry_hole_id = chosen.hole_id
            start_point = chosen.position
        shoring_required = any(b.keystone for b in blocks)
        if struct_row.shoring_json:
            shoring = ShoringResponse.model_validate_json(struct_row.shoring_json)
            if not shoring.meets_target_fos:
                shoring_required = True
                warnings.append(
                    f"Stored shoring FoS ({shoring.factor_of_safety:.2f}) is below target 2.0."
                )
    else:
        warnings.append(
            "No structural geometry from PC 3 exists for this mission; route marked UNCERTAIN."
        )

    if incomplete_geometry:
        warnings.append(
            "Structural geometry is incomplete or missing; route requires field verification."
        )

    waypoints, avoided_red, amber_crossed = _astar_3d(
        start=start_point,
        goal=target,
        blocks=blocks,
        clearance_m=payload.clearance_m,
    )
    total_len = round(
        sum(_distance(waypoints[i], waypoints[i + 1]) for i in range(len(waypoints) - 1)),
        3,
    )

    if incomplete_geometry:
        risk_level = "UNCERTAIN"
    elif amber_crossed:
        risk_level = "MODERATE"
    else:
        risk_level = "LOW"

    route = RescueRoute(
        route_id="ROUTE_001",
        entry_hole_id=entry_hole_id,
        waypoints=waypoints,
        total_length_m=total_len,
        risk_level=risk_level,
        uncertain_geometry=incomplete_geometry,
        avoided_red_blocks=avoided_red,
        amber_zones_crossed=amber_crossed,
        shoring_required=shoring_required,
        notes=(
            "3D voxel A* path avoiding RED blocks."
            if not incomplete_geometry
            else "3D voxel A* path planned without complete structural model (UNCERTAIN)."
        ),
    )

    response = RoutePlanResponse(
        mission_id=payload.mission_id,
        stage=MissionStageName.STAGE_6_EXTRACTION_PLAN,
        source_mode=SourceMode.LIVE,
        data_source="simulated",
        synthetic_data=bool(struct_row.synthetic_data) if struct_row is not None else True,
        units={"length": "m", "clearance": "m"},
        warnings=warnings,
        target=target,
        routes=[route],
    )

    db.add(
        RescueRouteORM(
            mission_id=payload.mission_id,
            payload_json=response.model_dump_json(),
        )
    )
    db.commit()

    record_stage_event(
        db,
        mission_id=payload.mission_id,
        stage=MissionStageName.STAGE_6_EXTRACTION_PLAN,
        status=route.risk_level,
        units={"length": "m"},
        confidence_or_uncertainty={"uncertain_geometry": route.uncertain_geometry},
        data_source="simulated",
        summary=f"Route {route.route_id} ({route.entry_hole_id} -> target): {route.total_length_m} m, risk={route.risk_level}.",
        payload={"kind": "route", "route_id": route.route_id, "length_m": route.total_length_m, "risk_level": route.risk_level},
    )
    return response


def get_latest_routes(db: Session, mission_id: str) -> Optional[RoutePlanResponse]:
    """Return the latest persisted route plan for a mission, or None."""
    get_mission_or_404(db, mission_id)
    row = db.scalar(
        select(RescueRouteORM)
        .where(RescueRouteORM.mission_id == mission_id)
        .order_by(RescueRouteORM.created_at.desc())
    )
    if row is None:
        return None
    parsed = RoutePlanResponse.model_validate_json(row.payload_json)
    parsed.source_mode = SourceMode.CACHED
    return parsed
