"""Milestone 1 verification tests: health, Mission Control CRUD, SQLite persistence, and contracts."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app
from backend.schemas.detection import DetectionResultResponse, SignalType
from backend.schemas.structural import (
    BlockClassification,
    ShoringResponse,
    StructureAnalysisResponse,
)


def _make_client(tmp_path: Path, **overrides) -> TestClient:
    defaults = {
        "pc2_mode": "mock",
        "pc3_mode": "mock",
        "pc3_auto_start": False,
    }
    defaults.update(overrides)
    settings = Settings(
        db_path=tmp_path / "test_subsurface.db",
        upload_dir=tmp_path / "uploads",
        **defaults,
    )
    app = create_app(settings)
    return TestClient(app)


def test_health_mock_mode_reports_ok(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["offline_ready"] is True
    assert body["database"]["connected"] is True
    assert body["engines"]["life_detection"]["mode"] == "mock"
    assert body["engines"]["structural"]["mode"] == "mock"


def test_health_reports_pc2_not_integrated_honestly(tmp_path: Path) -> None:
    with _make_client(tmp_path, pc2_mode="not_integrated") as client:
        resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["engines"]["life_detection"]["mode"] == "not_integrated"
    assert body["engines"]["life_detection"]["reachable"] is False


def test_health_degraded_when_remote_engine_unreachable(tmp_path: Path) -> None:
    with _make_client(
        tmp_path,
        pc2_mode="remote",
        pc2_base_url="http://127.0.0.1:59999",
        engine_timeout_sec=0.5,
    ) as client:
        resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "degraded"
    assert body["engines"]["life_detection"]["reachable"] is False
    assert body["engines"]["structural"]["reachable"] is True


def test_mission_crud_and_sqlite_persistence(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        r1 = client.post(
            "/api/mission",
            json={
                "title": "Sector 4 Collapse",
                "location": "North Wing",
                "incident_notes": "Concrete floor slab pancake",
            },
        )
        assert r1.status_code == 201
        m1 = r1.json()
        assert m1["mission_id"] == "MISSION_001"
        assert m1["status"] == "CREATED"

        r2 = client.post(
            "/api/mission",
            json={
                "mission_id": "MISSION_CUSTOM",
                "title": "Basement Void",
                "location": "Block C",
            },
        )
        assert r2.status_code == 201
        assert r2.json()["mission_id"] == "MISSION_CUSTOM"

        dup = client.post(
            "/api/mission",
            json={
                "mission_id": "MISSION_CUSTOM",
                "title": "Duplicate",
                "location": "Block C",
            },
        )
        assert dup.status_code == 409

        patch = client.patch(
            "/api/mission/MISSION_001",
            json={"status": "UNDER_ANALYSIS", "metadata": {"floors": 3}},
        )
        assert patch.status_code == 200
        assert patch.json()["status"] == "UNDER_ANALYSIS"
        assert patch.json()["metadata"] == {"floors": 3}

        dev = client.post(
            "/api/mission/MISSION_001/devices",
            json={
                "device_id": "android-squad-1",
                "device_name": "Rescue Tablet Alpha",
                "platform": "android",
            },
        )
        assert dev.status_code == 201
        assert dev.json()["status"] == "connected"

    # Re-instantiate app against same SQLite DB to verify persistence across restarts
    with _make_client(tmp_path) as client2:
        listing = client2.get("/api/mission")
        assert listing.status_code == 200
        assert listing.json()["count"] == 2

        detail = client2.get("/api/mission/MISSION_001")
        assert detail.status_code == 200
        data = detail.json()
        assert data["status"] == "UNDER_ANALYSIS"
        assert len(data["connected_devices"]) == 1
        assert data["connected_devices"][0]["device_id"] == "android-squad-1"


def test_missing_mission_returns_404(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        resp = client.get("/api/mission/MISSION_999")
    assert resp.status_code == 404


def test_shared_engineering_contracts_validate() -> None:
    det = DetectionResultResponse(
        mission_id="MISSION_001",
        detected=True,
        coordinates={"x": 2.4, "y": 3.1, "z": -4.2},
        uncertainty_radius_m=0.55,
        confidence=0.87,
        localization_error_m=0.42,
        signal_type=SignalType.POTENTIAL_HUMAN_ACTIVITY,
        decoy_rejected=True,
        snr_db=-7.5,
        channel_count=4,
    )
    assert det.detected is True

    struct = StructureAnalysisResponse(
        mission_id="MISSION_001",
        blocks=[
            {
                "block_id": "B12",
                "center": {"x": 2.0, "y": 2.5, "z": -1.5},
                "dimensions": {"width": 1.4, "height": 0.6, "depth": 1.2},
                "classification": BlockClassification.RED,
                "displacement_cm": 7.4,
                "keystone": True,
                "residual_bearing_capacity_kpa": 110.0,
            }
        ],
        entry_holes=[
            {"hole_id": "E1", "position": {"x": 0.5, "y": 0.5, "z": 0.0}, "clearance_m": 0.9}
        ],
        calculation_method="OpenSeesPy static model",
    )
    assert struct.blocks[0].keystone is True

    shoring = ShoringResponse(
        mission_id="MISSION_001",
        recommended=True,
        locations=[
            {"shoring_id": "SH1", "position": {"x": 1.8, "y": 2.2, "z": -1.8}, "capacity_kn": 45.0}
        ],
        factor_of_safety=2.1,
        load_kg=200.0,
        meets_target_fos=True,
        calculation_method="OpenSeesPy 200 kg point load check",
    )
    assert shoring.meets_target_fos is True
