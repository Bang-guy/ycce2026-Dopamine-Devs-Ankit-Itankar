from fastapi import FastAPI, HTTPException

from .analysis import analyze_scene
from .block_removal import analyze_all_block_removals, plan_sequential_removal
from .models import (
    BlockRemovalAnalysisRequest,
    BlockRemovalAnalysisResponse,
    RubbleScene,
    SequentialRemovalRequest,
    SequentialRemovalResponse,
    ShoringRequest,
    ShoringResponse,
    StructuralAnalysisRequest,
    StructuralAnalysisResponse,
)
from .pybullet_check import HAS_PYBULLET, run_rigid_body_settling_check
from .scene_loader import load_scenario
from .shoring import evaluate_shoring_with_mechanics
from .simulation import HAS_OPENSEES

app = FastAPI(
    title="SUB-SURFACE PC 3 Structural Intelligence",
    version="0.2.0",
)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "engine": "structural-intelligence",
        "openseespy_available": HAS_OPENSEES,
        "pybullet_available": HAS_PYBULLET,
    }


@app.get("/api/structure/scenarios/{scene_id}", response_model=RubbleScene)
def get_scenario(scene_id: str) -> RubbleScene:
    try:
        return load_scenario(scene_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/structure/analyze", response_model=StructuralAnalysisResponse)
def analyze(request: StructuralAnalysisRequest) -> StructuralAnalysisResponse:
    blocks, keystone_ids = analyze_scene(
        request.scene,
        request.simulated_displacements_m,
    )
    incomplete = any(
        block.classification.value == "AMBER" for block in blocks
    )

    caveats = [
        "This implementation is a structural decision-support prototype.",
        "AMBER means the assessment is incomplete or uncertain.",
        "GREEN does not authorize real-world block removal.",
        "Displacements must come from a validated structural simulation.",
    ]

    return StructuralAnalysisResponse(
        mission_id=request.scene.mission_id,
        scene_id=request.scene.scene_id,
        status="INCOMPLETE" if incomplete else "ANALYSIS_COMPLETE",
        blocks=blocks,
        keystone_ids=keystone_ids,
        caveats=caveats,
    )


@app.post(
    "/api/structure/analyze-removals",
    response_model=BlockRemovalAnalysisResponse,
)
def analyze_removals(
    request: BlockRemovalAnalysisRequest,
) -> BlockRemovalAnalysisResponse:
    try:
        return analyze_all_block_removals(request)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post(
    "/api/structure/removal-plan",
    response_model=SequentialRemovalResponse,
)
def removal_plan(
    request: SequentialRemovalRequest,
) -> SequentialRemovalResponse:
    try:
        return plan_sequential_removal(request)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/structure/shoring", response_model=ShoringResponse)
def evaluate(request: ShoringRequest) -> ShoringResponse:
    scene = request.scene
    if scene is None:
        try:
            scene = load_scenario(request.scene_id)
        except (FileNotFoundError, ValueError):
            scene = None

    recommended_id, enriched_configs, best_fos, meets_target, caveats = (
        evaluate_shoring_with_mechanics(
            configurations=request.configurations,
            scene=scene,
            load_kg=request.load_kg,
        )
    )
    status = "EVALUATED" if recommended_id else "INCOMPLETE"

    caveats.extend(
        [
            f"The {request.load_kg:.1f} kg rescuer load is the project evaluation assumption.",
            "This result is advisory and requires qualified engineering validation.",
        ]
    )

    return ShoringResponse(
        mission_id=request.mission_id,
        scene_id=request.scene_id,
        status=status,
        configurations=enriched_configs,
        recommended_configuration_id=recommended_id,
        computed_factor_of_safety=best_fos,
        load_kg=request.load_kg,
        meets_target_fos=meets_target,
        caveats=caveats,
    )


@app.get("/api/structure/rigid-body-check/{scene_id}")
def rigid_body_check(scene_id: str) -> dict:
    try:
        scene = load_scenario(scene_id)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    try:
        displacements_m = run_rigid_body_settling_check(scene)
    except RuntimeError as error:
        raise HTTPException(status_code=501, detail=str(error)) from error
    return {
        "scene_id": scene.scene_id,
        "method": "PyBullet rigid-body contact check (non-FEA visualization check)",
        "displacements_m": displacements_m,
    }
