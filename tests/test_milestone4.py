"""Milestone 4 verification tests: mission delete, error envelopes, 3D A* route planner, and reports."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.database.models import StructuralResultORM
from backend.main import create_app
from backend.schemas.structural import BlockClassification, StructureAnalysisResponse


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        db_path=tmp_path / "test_m4.db",
        upload_dir=tmp_path / "uploads",
        pc3_auto_start=False,
    )
    app = create_app(settings)
    return TestClient(app)


def test_delete_mission_and_standard_error_envelope(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        created = client.post(
            "/api/mission",
            json={"title": "Temp Disaster", "location": "Zone Z"},
        )
        assert created.status_code == 201
        mid = created.json()["mission_id"]

        deleted = client.delete(f"/api/mission/{mid}")
        assert deleted.status_code == 204

        missing = client.get(f"/api/mission/{mid}")
        assert missing.status_code == 404
        err = missing.json()
        assert err["error_code"] == "HTTP_404"
        assert err["source"] == "pc1"
        assert "timestamp" in err


def test_route_planner_flags_uncertain_without_structure(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "No Structure Yet", "location": "Sector 2"},
        ).json()["mission_id"]

        resp = client.post(
            "/api/routes",
            json={"mission_id": mid, "target": {"x": 2.0, "y": 2.0, "z": -1.0}},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert len(body["routes"]) == 1
        assert body["routes"][0]["risk_level"] == "UNCERTAIN"
        assert body["routes"][0]["uncertain_geometry"] is True

        fetched = client.get(f"/api/routes?mission_id={mid}")
        assert fetched.status_code == 200
        assert fetched.json()["source_mode"] == "cached"


def test_route_planner_avoids_red_blocks_and_generates_report(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "Rubble Corridor", "location": "Sector 7"},
        ).json()["mission_id"]

        # Seed a persisted PC 3 structural fixture directly in SQLite to test PC 1 route avoidance
        struct = StructureAnalysisResponse(
            mission_id=mid,
            incomplete_geometry=False,
            blocks=[
                {
                    "block_id": "B_RED",
                    "center": {"x": 1.5, "y": 0.0, "z": 0.0},
                    "dimensions": {"width": 1.0, "height": 1.0, "depth": 1.0},
                    "classification": BlockClassification.RED,
                    "displacement_cm": 8.0,
                    "keystone": True,
                }
            ],
            entry_holes=[
                {"hole_id": "E1", "position": {"x": 0.0, "y": 0.0, "z": 0.0}, "clearance_m": 0.9}
            ],
            calculation_method="Test fixture",
        )
        with client.app.state.session_factory() as db:
            db.add(
                StructuralResultORM(
                    mission_id=mid,
                    source_mode="live",
                    synthetic_data=True,
                    payload_json=struct.model_dump_json(),
                )
            )
            db.commit()

        resp = client.post(
            "/api/routes",
            json={
                "mission_id": mid,
                "entry_hole_id": "E1",
                "target": {"x": 3.0, "y": 0.0, "z": 0.0},
                "clearance_m": 0.4,
            },
        )
        assert resp.status_code == 201
        route = resp.json()["routes"][0]
        assert route["uncertain_geometry"] is False
        assert "B_RED" in route["avoided_red_blocks"]
        # Waypoints must go around B_RED (so at least one waypoint moves off y=0 or z=0)
        assert any(abs(wp["y"]) > 0.1 or abs(wp["z"]) > 0.1 for wp in route["waypoints"])

        report = client.get(f"/api/reports/{mid}")
        assert report.status_code == 200
        rep_json = report.json()
        assert "B_RED" in rep_json["markdown"]
        assert "UNAVAILABLE" in rep_json["markdown"]  # Life Detection not yet stored
