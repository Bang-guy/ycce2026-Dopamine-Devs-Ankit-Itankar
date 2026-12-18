from fastapi import FastAPI

from .analysis import analyze_scene, evaluate_shoring
from .models import (
    ShoringRequest,
    ShoringResponse,
    StructuralAnalysisRequest,
    StructuralAnalysisResponse,
)

app = FastAPI(
    title="SUB-SURFACE PC 3 Structural Intelligence",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "engine": "structural-intelligence"}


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


@app.post("/api/structure/shoring", response_model=ShoringResponse)
def evaluate(request: ShoringRequest) -> ShoringResponse:
    recommended_id, caveats = evaluate_shoring(request.configurations)
    status = "EVALUATED" if recommended_id else "INCOMPLETE"

    caveats.extend(
        [
            "The 200 kg rescuer load is the project evaluation assumption.",
            "This result is advisory and requires qualified engineering validation.",
        ]
    )

    return ShoringResponse(
        mission_id=request.mission_id,
        scene_id=request.scene_id,
        status=status,
        configurations=request.configurations,
        recommended_configuration_id=recommended_id,
        caveats=caveats,
    )
