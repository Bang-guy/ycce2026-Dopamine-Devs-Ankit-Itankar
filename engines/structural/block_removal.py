from math import isfinite, prod
from typing import Dict, List, Optional, Set

import numpy as np

from .models import (
    BlockRemovalAnalysisRequest,
    BlockRemovalAnalysisResponse,
    BlockRemovalOutcome,
    RubbleBlock,
    RubbleScene,
)
from .simulation import HAS_OPENSEES, OPENSEES_LOCK, ops

KEYSTONE_DISPLACEMENT_M = 0.05

DEFECT_STIFFNESS_MULTIPLIER: Dict[str, float] = {
    "LOW": 0.90,
    "MEDIUM": 0.75,
    "HIGH": 0.50,
}


def block_defect_multiplier(block: RubbleBlock) -> float:
    """Return conservative stiffness/capacity reduction factor from concrete defects."""
    if not block.defects:
        return 1.0
    return min(DEFECT_STIFFNESS_MULTIPLIER.get(d.severity, 0.75) for d in block.defects)


def _blocks_without_ground_path(
    scene: RubbleScene,
    removed_block_id: Optional[str] = None,
) -> List[str]:
    active_blocks = [
        block for block in scene.blocks if block.id != removed_block_id
    ]
    active_ids = {block.id for block in active_blocks}
    adjacency: Dict[str, Set[str]] = {block_id: set() for block_id in active_ids}
    grounded: Set[str] = set()

    for block in active_blocks:
        for support_id in block.support_ids:
            if support_id == "ground":
                grounded.add(block.id)
            elif support_id in active_ids:
                adjacency[block.id].add(support_id)
                adjacency[support_id].add(block.id)

    reachable = set(grounded)
    pending = list(grounded)
    while pending:
        current = pending.pop()
        for neighbor in adjacency[current] - reachable:
            reachable.add(neighbor)
            pending.append(neighbor)

    return sorted(active_ids - reachable)


def _solve_displacements_numpy(
    active_blocks: List[RubbleBlock],
    links: Set[tuple[str, str]],
    link_stiffness: Dict[tuple[str, str], float],
    loads_n: Dict[str, float],
) -> Dict[str, float]:
    """Exact 1D vertical linear spring matrix solver K*u = F matching OpenSeesPy."""
    idx_map = {block.id: idx for idx, block in enumerate(active_blocks)}
    n = len(active_blocks)
    stiffness_matrix = np.zeros((n, n), dtype=np.float64)
    force_vector = np.zeros(n, dtype=np.float64)

    for block in active_blocks:
        force_vector[idx_map[block.id]] = -loads_n[block.id]

    for link in sorted(links):
        first_id, second_id = link
        k = link_stiffness[link]
        if first_id == "ground":
            j = idx_map[second_id]
            stiffness_matrix[j, j] += k
        elif second_id == "ground":
            i = idx_map[first_id]
            stiffness_matrix[i, i] += k
        else:
            i = idx_map[first_id]
            j = idx_map[second_id]
            stiffness_matrix[i, i] += k
            stiffness_matrix[j, j] += k
            stiffness_matrix[i, j] -= k
            stiffness_matrix[j, i] -= k

    solved = np.linalg.solve(stiffness_matrix, force_vector)
    displacements = {
        block.id: float(solved[idx_map[block.id]]) for block in active_blocks
    }
    if any(not isfinite(value) for value in displacements.values()):
        raise RuntimeError("Spring-network solver returned a non-finite displacement")
    return displacements


def _solve_displacements(
    request: BlockRemovalAnalysisRequest,
    removed_block_id: Optional[str] = None,
) -> Dict[str, float]:
    active_blocks = [
        block for block in request.scene.blocks if block.id != removed_block_id
    ]
    if not active_blocks:
        return {}

    blocks_by_id = {block.id: block for block in active_blocks}
    links: Set[tuple[str, str]] = set()
    for block in active_blocks:
        for support_id in block.support_ids:
            if support_id == "ground":
                links.add((block.id, "ground"))
            elif support_id in blocks_by_id:
                pair = tuple(sorted((block.id, support_id)))
                links.add((pair[0], pair[1]))

    link_stiffness: Dict[tuple[str, str], float] = {}
    for link in links:
        a, b = link
        mult_a = block_defect_multiplier(blocks_by_id[a]) if a != "ground" else 1.0
        mult_b = block_defect_multiplier(blocks_by_id[b]) if b != "ground" else 1.0
        link_stiffness[link] = request.contact_stiffness_n_m * min(mult_a, mult_b)

    loads_n: Dict[str, float] = {}
    for block in active_blocks:
        volume_m3 = prod(block.dimensions_m)
        weight_n = volume_m3 * request.density_kg_m3 * request.gravity_m_s2
        load_n = weight_n + request.applied_loads_n.get(block.id, 0.0)
        if not isfinite(load_n):
            raise ValueError(f"computed load for block {block.id!r} is not finite")
        loads_n[block.id] = load_n

    if not HAS_OPENSEES or ops is None:
        return _solve_displacements_numpy(active_blocks, links, link_stiffness, loads_n)

    node_tags = {block.id: index + 1 for index, block in enumerate(active_blocks)}
    ground_tag = len(active_blocks) + 1

    with OPENSEES_LOCK:
        ops.wipe()
        try:
            ops.model("basic", "-ndm", 1, "-ndf", 1)
            ops.node(ground_tag, 0.0)
            ops.fix(ground_tag, 1)
            for block_id, node_tag in node_tags.items():
                ops.node(node_tag, 0.0)

            for mat_tag, link in enumerate(sorted(links), start=1):
                first_id, second_id = link
                ops.uniaxialMaterial("Elastic", mat_tag, link_stiffness[link])
                first_node = (
                    ground_tag if first_id == "ground" else node_tags[first_id]
                )
                second_node = (
                    ground_tag if second_id == "ground" else node_tags[second_id]
                )
                ops.element(
                    "zeroLength",
                    mat_tag,
                    first_node,
                    second_node,
                    "-mat",
                    mat_tag,
                    "-dir",
                    1,
                )

            ops.timeSeries("Linear", 1)
            ops.pattern("Plain", 1, 1)
            for block in active_blocks:
                ops.load(node_tags[block.id], -loads_n[block.id])

            ops.constraints("Plain")
            ops.numberer("Plain")
            ops.system("BandGeneral")
            ops.test("NormDispIncr", 1e-12, 10)
            ops.algorithm("Linear")
            ops.integrator("LoadControl", 1.0)
            ops.analysis("Static")

            if ops.analyze(1) != 0:
                raise RuntimeError(
                    "OpenSeesPy failed to solve the vertical spring-network model"
                )

            displacements = {
                block_id: float(ops.nodeDisp(node_tag, 1))
                for block_id, node_tag in node_tags.items()
            }
            if any(not isfinite(value) for value in displacements.values()):
                raise RuntimeError(
                    "OpenSeesPy returned a non-finite block displacement"
                )
            return displacements
        finally:
            ops.wipe()


def analyze_all_block_removals(
    request: BlockRemovalAnalysisRequest,
) -> BlockRemovalAnalysisResponse:
    disconnected_baseline = _blocks_without_ground_path(request.scene)
    if disconnected_baseline:
        raise ValueError(
            "baseline scene has blocks without a support path to ground: "
            + ", ".join(disconnected_baseline)
        )

    baseline = _solve_displacements(request)
    outcomes: List[BlockRemovalOutcome] = []

    for block in request.scene.blocks:
        remaining_ids = {
            candidate.id
            for candidate in request.scene.blocks
            if candidate.id != block.id
        }
        if not remaining_ids:
            outcomes.append(
                BlockRemovalOutcome(
                    removed_block_id=block.id,
                    status="NO_REMAINING_BLOCKS",
                )
            )
            continue

        disconnected = _blocks_without_ground_path(request.scene, block.id)
        if disconnected:
            outcomes.append(
                BlockRemovalOutcome(
                    removed_block_id=block.id,
                    status="NO_LOAD_PATH",
                    disconnected_block_ids=disconnected,
                )
            )
            continue

        post_removal = _solve_displacements(request, block.id)
        displacement_changes = {
            block_id: abs(post_removal[block_id] - baseline[block_id])
            for block_id in remaining_ids
        }
        most_affected_block_id = max(
            displacement_changes,
            key=displacement_changes.__getitem__,
        )
        max_displacement_change_m = displacement_changes[most_affected_block_id]
        outcomes.append(
            BlockRemovalOutcome(
                removed_block_id=block.id,
                status="SOLVED",
                post_removal_displacements_m=post_removal,
                max_displacement_change_m=max_displacement_change_m,
                most_affected_block_id=most_affected_block_id,
                is_keystone=max_displacement_change_m > KEYSTONE_DISPLACEMENT_M,
            )
        )

    solver_note = (
        "Solved via OpenSeesPy 1D vertical spring network."
        if HAS_OPENSEES
        else "Solved via exact NumPy linear spring-matrix fallback (OpenSeesPy absent in Python 3.14 env)."
    )

    return BlockRemovalAnalysisResponse(
        mission_id=request.scene.mission_id,
        scene_id=request.scene.scene_id,
        analysis_model="1D_VERTICAL_SPRING_NETWORK_SURROGATE",
        density_kg_m3=request.density_kg_m3,
        contact_stiffness_n_m=request.contact_stiffness_n_m,
        gravity_m_s2=request.gravity_m_s2,
        applied_loads_n=request.applied_loads_n,
        baseline_displacements_m=baseline,
        removals=outcomes,
        caveats=[
            solver_note,
            "Concrete defect stiffness reduction applied: LOW=0.90x, MEDIUM=0.75x, HIGH=0.50x.",
            "This is a 1D vertical linear spring-network surrogate, not full 3D FEA.",
            "The model excludes one-way contact, friction, rotation, cracking, and material failure.",
            "NO_LOAD_PATH means this model cannot solve the removal case; it is not a measured displacement.",
            "Results are synthetic decision-support output and do not authorize real-world removal.",
        ],
    )
