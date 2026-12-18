"""Headless PyBullet rigid-body contact verification for rubble geometry.

Used strictly for rigid-body settling/contact visualization and sanity checks,
never as a substitute for structural finite-element analysis.
"""

from __future__ import annotations

from math import prod, sqrt
from typing import Dict

try:
    import pybullet as p

    HAS_PYBULLET = True
except ImportError:  # pragma: no cover - optional when pybullet wheel absent in Python 3.11
    p = None
    HAS_PYBULLET = False

from .models import RubbleScene

CONCRETE_DENSITY_KG_M3 = 2400.0


def run_rigid_body_settling_check(
    scene: RubbleScene,
    steps: int = 120,
) -> Dict[str, float]:
    """Run headless PyBullet rigid-body check and return displacement magnitude (m) per block."""
    if not HAS_PYBULLET or p is None:
        raise RuntimeError("PyBullet is not installed in this Python environment")

    client_id = p.connect(p.DIRECT)
    try:
        p.setGravity(0, 0, -9.81, physicsClientId=client_id)
        plane_shape = p.createCollisionShape(
            p.GEOM_BOX, halfExtents=[50.0, 50.0, 0.5], physicsClientId=client_id
        )
        p.createMultiBody(
            baseMass=0.0,
            baseCollisionShapeIndex=plane_shape,
            basePosition=[0.0, 0.0, -0.5],
            physicsClientId=client_id,
        )

        body_ids: Dict[str, tuple[int, tuple[float, float, float]]] = {}
        for block in scene.blocks:
            half_extents = [d / 2.0 for d in block.dimensions_m]
            mass = prod(block.dimensions_m) * CONCRETE_DENSITY_KG_M3
            col_shape = p.createCollisionShape(
                p.GEOM_BOX, halfExtents=half_extents, physicsClientId=client_id
            )
            start_pos = (block.center.x, block.center.y, block.center.z)
            body_id = p.createMultiBody(
                baseMass=mass,
                baseCollisionShapeIndex=col_shape,
                basePosition=list(start_pos),
                physicsClientId=client_id,
            )
            p.changeDynamics(
                body_id,
                -1,
                lateralFriction=0.65,
                restitution=0.05,
                physicsClientId=client_id,
            )
            body_ids[block.id] = (body_id, start_pos)

        for _ in range(steps):
            p.stepSimulation(physicsClientId=client_id)

        displacements_m: Dict[str, float] = {}
        for block_id, (body_id, start_pos) in body_ids.items():
            end_pos, _ = p.getBasePositionAndOrientation(body_id, physicsClientId=client_id)
            disp = sqrt(
                (end_pos[0] - start_pos[0]) ** 2
                + (end_pos[1] - start_pos[1]) ** 2
                + (end_pos[2] - start_pos[2]) ** 2
            )
            displacements_m[block_id] = round(disp, 4)
        return displacements_m
    finally:
        p.disconnect(physicsClientId=client_id)
