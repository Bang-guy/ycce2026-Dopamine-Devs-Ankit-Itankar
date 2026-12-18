from typing import Dict, Iterable, List, Optional

from .models import (
    BlockAnalysis,
    Classification,
    RubbleScene,
    ShoringConfiguration,
)

KEYSTONE_DISPLACEMENT_M = 0.05
RESCUER_LOAD_KG = 200.0
TARGET_FACTOR_OF_SAFETY = 2.0


def analyze_scene(
    scene: RubbleScene,
    simulated_displacements_m: Dict[str, float],
) -> tuple[List[BlockAnalysis], List[str]]:
    analyses: List[BlockAnalysis] = []
    keystone_ids: List[str] = []
    block_ids = {block.id for block in scene.blocks}

    for block in scene.blocks:
        displacement = simulated_displacements_m.get(block.id)

        if displacement is not None and displacement > KEYSTONE_DISPLACEMENT_M:
            classification = Classification.RED
            keystone_ids.append(block.id)
            reason = (
                f"Removal produced {displacement:.3f} m displacement, "
                "which exceeds the 0.050 m keystone threshold."
            )
        elif displacement is None:
            classification = Classification.AMBER
            reason = "Removal displacement was not supplied by a structural simulation."
        elif block.defects or not block.support_ids:
            classification = Classification.AMBER
            reason = "Displacement was provided, but defect or support uncertainty remains."
        else:
            classification = Classification.GREEN
            reason = (
                "The block passed the configured simulation checks; this is not "
                "a real-world authorization for removal."
            )

        analyses.append(
            BlockAnalysis(
                block_id=block.id,
                classification=classification,
                displacement_m=displacement,
                residual_bearing_capacity_kpa=block.residual_bearing_capacity_kpa,
                reason=reason,
            )
        )

    unknown_ids = sorted(set(simulated_displacements_m) - block_ids)
    for unknown_id in unknown_ids:
        analyses.append(
            BlockAnalysis(
                block_id=unknown_id,
                classification=Classification.AMBER,
                reason="Displacement key did not match a block in the rubble scene.",
            )
        )

    return analyses, keystone_ids


def evaluate_shoring(
    configurations: Iterable[ShoringConfiguration],
) -> tuple[Optional[str], List[str]]:
    valid: List[ShoringConfiguration] = []
    caveats: List[str] = []

    for configuration in configurations:
        if configuration.factor_of_safety is None:
            caveats.append(
                f"{configuration.configuration_id}: Factor of Safety was not supplied."
            )
            continue
        valid.append(configuration)

    if not valid:
        return None, caveats or [
            "No configuration contained a calculated Factor of Safety."
        ]

    compliant = [
        configuration
        for configuration in valid
        if configuration.factor_of_safety >= TARGET_FACTOR_OF_SAFETY
    ]
    if not compliant:
        return None, ["No evaluated configuration met FoS >= 2.0."]

    compliant.sort(
        key=lambda configuration: (
            configuration.factor_of_safety or 0,
            configuration.bearing_capacity_kpa or 0,
        ),
        reverse=True,
    )
    return compliant[0].configuration_id, caveats
