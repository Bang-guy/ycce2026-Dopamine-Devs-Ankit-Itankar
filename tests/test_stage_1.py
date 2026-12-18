"""Stage 1 Macro Triage rule-based priority scoring & sitemap upload tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        db_path=tmp_path / "test_stage1.db",
        upload_dir=tmp_path / "uploads",
        pc2_mode="local",
        pc2_auto_start=False,
        pc3_mode="local",
        pc3_auto_start=False,
    )


def test_stage_1_macro_triage_scoring_and_persistence(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    app = create_app(settings)

    with TestClient(app) as client:
        res = client.post(
            "/api/mission",
            json={"mission_id": "M_STAGE1", "title": "Triage Test", "location": "Sector 1"},
        )
        assert res.status_code == 201

        # Upload a PNG sitemap/drone placeholder
        upload_resp = client.post(
            "/api/uploads/M_STAGE1",
            data={"artifact_type": "sitemap"},
            files={"file": ("drone_map.png", b"\x89PNG\r\n\x1a\nfakemap", "image/png")},
        )
        assert upload_resp.status_code == 201
        art_id = upload_resp.json()["id"]

        triage_resp = client.post(
            "/api/triage/analyze",
            json={
                "mission_id": "M_STAGE1",
                "artifact_id": art_id,
                "zones": [
                    {
                        "zone_id": "Z_HIGH",
                        "label": "Stairwell Void",
                        "features": ["stairwell", "void", "lean_to_slab"],
                        "floors_above": 4,
                        "accessibility": "moderate",
                    },
                    {
                        "zone_id": "Z_LOW",
                        "label": "Open Yard",
                        "features": [],
                        "floors_above": 0,
                        "accessibility": "blocked",
                    },
                ],
                "data_source": "simulated",
            },
        )
        assert triage_resp.status_code == 200
        body = triage_resp.json()
        assert body["zones"][0]["zone_id"] == "Z_HIGH"
        assert body["zones"][0]["priority_score"] > body["zones"][1]["priority_score"]
        assert "not a life detector" in body["heuristic_notice"].lower()

        cached = client.get("/api/triage/results?mission_id=M_STAGE1")
        assert cached.status_code == 200
        assert cached.json()["source_mode"] == "cached"

        stages = client.get("/api/mission/M_STAGE1/stages")
        assert "STAGE_1_MACRO_TRIAGE" in stages.json()["completed_stages"]
