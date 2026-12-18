"""Milestone B & C verification tests: custom uploaded scene analysis, artifact delete, and grounded assistant."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app
from backend.schemas.structural import StructureAnalyzeRequest
from backend.services.pc3_gateway import PC3Gateway
from engines.structural.api import app as structural_app


def _make_client(tmp_path: Path, **overrides) -> TestClient:
    defaults = {"pc3_mode": "local", "pc3_auto_start": False}
    defaults.update(overrides)
    settings = Settings(
        db_path=tmp_path / "test_bc.db",
        upload_dir=tmp_path / "uploads",
        **defaults,
    )
    return TestClient(create_app(settings))


def test_custom_uploaded_json_scene_analysis_and_delete(tmp_path: Path) -> None:
    settings = Settings(
        db_path=tmp_path / "test_bc_custom.db",
        upload_dir=tmp_path / "uploads",
        pc3_mode="local",
        pc3_base_url="http://127.0.0.1:8002",
        pc3_auto_start=False,
    )
    app = create_app(settings)

    custom_scene = {
        "mission_id": "CUSTOM-1",
        "scene_id": "custom_upload_01",
        "entry_holes": [
            {"hole_id": "E_CUSTOM", "position": {"x": 0.0, "y": -1.2, "z": 0.3}, "clearance_m": 0.8}
        ],
        "blocks": [
            {
                "id": "C1",
                "center": {"x": 0.0, "y": 0.0, "z": 0.25},
                "dimensions_m": [1.5, 1.0, 0.5],
                "support_ids": ["ground"],
                "defects": [],
            },
            {
                "id": "C2",
                "center": {"x": 0.0, "y": 0.0, "z": 0.75},
                "dimensions_m": [1.0, 1.0, 0.5],
                "support_ids": ["C1"],
                "defects": [{"type": "crack", "severity": "HIGH"}],
            },
        ],
    }

    with TestClient(app) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "Custom Upload Mission", "location": "Sector 8"},
        ).json()["mission_id"]

        up = client.post(
            f"/api/uploads/{mid}",
            data={"artifact_type": "rubble"},
            files={
                "file": (
                    "custom_scene.json",
                    json.dumps(custom_scene).encode("utf-8"),
                    "application/json",
                )
            },
        )
        assert up.status_code == 201
        artifact_id = up.json()["id"]

        import asyncio

        gw = PC3Gateway(
            settings=settings,
            transport=httpx.ASGITransport(app=structural_app),
        )
        with app.state.session_factory() as db:
            analyzed = asyncio.run(
                gw.analyze_structure(
                    db=db,
                    payload=StructureAnalyzeRequest(
                        mission_id=mid,
                        artifact_id=artifact_id,
                        density_kg_m3=2500.0,
                        contact_stiffness_n_m=500_000.0,
                    ),
                )
            )
        assert [b.block_id for b in analyzed.blocks] == ["C1", "C2"]
        assert analyzed.entry_holes[0].hole_id == "E_CUSTOM"

        # Query grounded assistant for C1 and missing Life Detection
        q_c1 = client.post(
            "/api/assistant",
            json={"mission_id": mid, "question": "Why is block C1 AMBER?"},
        )
        assert q_c1.status_code == 200
        assert "C1" in q_c1.json()["answer"]
        assert "AMBER" in q_c1.json()["answer"]

        q_life = client.post(
            "/api/assistant",
            json={"mission_id": mid, "question": "What is the victim location?"},
        )
        assert q_life.status_code == 200
        assert "unavailable" in q_life.json()["answer"].lower()
        assert q_life.json()["missing_data"] == "life_detection"

        # Delete uploaded artifact
        del_resp = client.delete(f"/api/uploads/{mid}/{artifact_id}")
        assert del_resp.status_code == 204
        assert client.get(f"/api/uploads/{mid}").json()["count"] == 0
