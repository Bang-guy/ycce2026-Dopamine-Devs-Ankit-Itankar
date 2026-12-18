"""Static equilibrium shoring and Factor of Safety (FoS) calculator.

Calculates FoS against tributary concrete dead load plus 200 kg rescuer load,
discounted by concrete defect severity multipliers.
"""

from __future__ import annotations

from math import prod
from typing import List, Optional, Tuple

from .analysis import RESCUER_LOAD_KG, TARGET_FACTOR_OF_SAFETY, evaluate_shoring
from .block_removal import block_defect_multiplier
from .models import RubbleScene, ShoringConfiguration

DEFAULT_CONCRETE_DENSITY_KG_M3 = 2400.0
GRAVITY_M_S2 = 9.81
DEFAULT_PROP_CAPACITY_KN = 45.0


def compute_tributary_demand_kn(
    scene: RubbleScene,
    target_block_id: Optional[str] = None,
    rescuer_load_kg: float = RESCUER_LOAD_KG,
) -> float:
    """Compute vertical demand (kN) from tributary concrete weight + rescuer load."""
    blocks_by_id = {b.id: b for b in scene.blocks}
    if target_block_id and target_block_id in blocks_by_id:
        relevant = [blocks_by_id[target_block_id]]
        for block in scene.blocks:
            if target_block_id in block.support_ids:
                relevant.append(block)
    else:
        relevant = list(scene.blocks)

    dead_weight_n = sum(
        prod(b.dimensions_m) * DEFAULT_CONCRETE_DENSITY_KG_M3 * GRAVITY_M_S2
        for b in relevant
    )
    live_load_n = rescuer_load_kg * GRAVITY_M_S2
    return (dead_weight_n + live_load_n) / 1000.0


def evaluate_shoring_with_mechanics(
    configurations: List[ShoringConfiguration],
    scene: Optional[RubbleScene],
    load_kg: float = RESCUER_LOAD_KG,
) -> Tuple[Optional[str], List[ShoringConfiguration], Optional[float], bool, List[str]]:
    """Evaluate shoring configs: use explicit FoS if supplied, else compute from capacity_kn."""
    caveats: List[str] = []
    enriched: List[ShoringConfiguration] = []
    blocks_by_id = {b.id: b for b in scene.blocks} if scene else {}

    for cfg in configurations:
        if cfg.factor_of_safety is not None:
            enriched.append(cfg)
            continue

        if cfg.capacity_kn is not None and scene is not None:
            prop_count = max(1, len(cfg.positions))
            target_block = blocks_by_id.get(cfg.block_id)
            defect_mult = block_defect_multiplier(target_block) if target_block else 1.0
            effective_capacity_kn = cfg.capacity_kn * prop_count * defect_mult
            demand_kn = compute_tributary_demand_kn(
                scene=scene,
                target_block_id=cfg.block_id if target_block else None,
                rescuer_load_kg=load_kg,
            )
            computed_fos = round(effective_capacity_kn / demand_kn, 3)
            enriched.append(
                cfg.model_copy(update={"factor_of_safety": computed_fos})
            )
            caveats.append(
                f"{cfg.configuration_id}: Computed static equilibrium FoS={computed_fos:.2f} "
                f"(capacity={effective_capacity_kn:.1f} kN vs demand={demand_kn:.1f} kN, defect_mult={defect_mult:.2f})."
            )
        else:
            enriched.append(cfg)

    recommended_id, eval_caveats = evaluate_shoring(enriched)
    caveats.extend(eval_caveats)

    best_fos: Optional[float] = None
    if recommended_id is not None:
        chosen = next((c for c in enriched if c.configuration_id == recommended_id), None)
        best_fos = chosen.factor_of_safety if chosen else None
    elif enriched:
        fos_values = [c.factor_of_safety for c in enriched if c.factor_of_safety is not None]
        if fos_values:
            best_fos = max(fos_values)

    meets_target = best_fos is not None and best_fos >= TARGET_FACTOR_OF_SAFETY
    return recommended_id, enriched, best_fos, meets_target, caveats
