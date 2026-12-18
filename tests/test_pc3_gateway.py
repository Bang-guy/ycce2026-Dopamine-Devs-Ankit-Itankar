"""Tests for PC3Gateway (:8002) request translation, validation, and failure handling."""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app
from backend.schemas.structural import (
    BlockClassification,
    ShoringRequest,
    StructureAnalyzeRequest,
)
from backend.services.pc3_gateway import PC3Gateway


def _make_client(tmp_path: Path, **overrides) -> TestClient:
    defaults = {"pc3_auto_start": False}
    defaults.update(overrides)
    settings = Settings(
        db_path=tmp_path / "test_pc3_gw.db",
        upload_dir=tmp_path / "uploads",
        **defaults,
    )
    return TestClient(create_app(settings))


def test_structure_analyze_returns_503_when_pc3_not_remote(tmp_path: Path) -> None:
    with _make_client(tmp_path, pc3_mode="mock") as client:
        mid = client.post(
            "/api/mission",
            json={"title": "PC3 Offline Test", "location": "Sector 1"},
        ).json()["mission_id"]

        resp = client.post(
            "/api/structure/analyze",
            json={"mission_id": mid, "scene_ref": "synthetic_rubble_01"},
        )
        assert resp.status_code == 503
        assert "PC3_MODE" in resp.json()["detail"]


def test_structure_analyze_returns_503_when_pc3_unreachable(tmp_path: Path) -> None:
    with _make_client(
        tmp_path,
        pc3_mode="remote",
        pc3_base_url="http://127.0.0.1:59998",
        engine_timeout_sec=0.5,
    ) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "PC3 Unreachable", "location": "Sector 2"},
        ).json()["mission_id"]

        resp = client.post(
            "/api/structure/analyze",
            json={"mission_id": mid, "scene_ref": "synthetic_rubble_01"},
        )
        assert resp.status_code == 503
        assert "unreachable" in resp.json()["detail"].lower()


def test_pc3_gateway_translates_and_preserves_amber_no_load_path(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/structure/scenarios/synthetic_rubble_01":
            return httpx.Response(
                200,
                json={
                    "mission_id": "DEMO-MISSION-001",
                    "scene_id": "synthetic_rubble_01",
                    "blocks": [
                        {
                            "id": "B01",
                            "center": {"x": 0.0, "y": 0.0, "z": 0.25},
                            "dimensions_m": [2.0, 1.0, 0.5],
                            "support_ids": ["ground"],
                            "defects": [],
                        },
                        {
                            "id": "B02",
                            "center": {"x": 1.5, "y": 0.0, "z": 0.75},
                            "dimensions_m": [1.0, 1.0, 0.5],
                            "support_ids": ["B01"],
                            "defects": [{"type": "surface_crack", "severity": "LOW"}],
                        },
                    ],
                },
            )
        if request.url.path == "/api/structure/analyze-removals":
            return httpx.Response(
                200,
                json={
                    "mission_id": "DEMO-MISSION-001",
                    "scene_id": "synthetic_rubble_01",
                    "analysis_model": "1D_VERTICAL_SPRING_NETWORK_SURROGATE",
                    "removals": [
                        {
                            "removed_block_id": "B01",
                            "status": "NO_LOAD_PATH",
                            "disconnected_block_ids": ["B02"],
                            "max_displacement_change_m": None,
                            "is_keystone": None,
                        },
                        {
                            "removed_block_id": "B02",
                            "status": "SOLVED",
                            "disconnected_block_ids": [],
                            "max_displacement_change_m": 0.062,
                            "most_affected_block_id": "B01",
                            "is_keystone": True,
                        },
                    ],
                    "caveats": ["1D surrogate excludes 3D contact."],
                },
            )
        if request.url.path == "/api/structure/analyze":
            return httpx.Response(
                200,
                json={
                    "mission_id": "DEMO-MISSION-001",
                    "scene_id": "synthetic_rubble_01",
                    "status": "INCOMPLETE",
                    "blocks": [
                        {
                            "block_id": "B01",
                            "classification": "AMBER",
                            "displacement_m": None,
                            "residual_bearing_capacity_kpa": None,
                            "reason": "Removal displacement was not supplied by a structural simulation.",
                        },
                        {
                            "block_id": "B02",
                            "classification": "RED",
                            "displacement_m": 0.062,
                            "residual_bearing_capacity_kpa": None,
                            "reason": "Exceeds 0.050 m keystone threshold.",
                        },
                    ],
                    "keystone_ids": ["B02"],
                    "caveats": ["GREEN does not authorize real-world block removal."],
                },
            )
        return httpx.Response(404)

    settings = Settings(
        db_path=tmp_path / "test_gw_map.db",
        upload_dir=tmp_path / "uploads",
        pc3_mode="remote",
        pc3_base_url="http://pc3.local:8002",
        pc3_auto_start=False,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "Mapped PC3", "location": "Zone A"},
        ).json()["mission_id"]

    gateway = PC3Gateway(settings=settings, transport=httpx.MockTransport(handler))
    with app.state.session_factory() as db:
        result = asyncio.run(
            gateway.analyze_structure(
                db=db,
                payload=StructureAnalyzeRequest(mission_id=mid, scene_ref="synthetic_rubble_01"),
            )
        )

    assert result.incomplete_geometry is True
    assert len(result.blocks) == 2
    b1, b2 = result.blocks
    assert b1.classification == BlockClassification.AMBER
    assert b1.displacement_cm is None
    assert b2.classification == BlockClassification.RED
    assert b2.displacement_cm == 6.2
    assert b2.keystone is True
    assert b2.defects[0].severity == "low"
    assert any("NO_LOAD_PATH" in w or "without ground load path" in w for w in result.warnings)


def test_pc3_gateway_handles_timeout_and_shoring_incomplete(tmp_path: Path) -> None:
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    settings = Settings(
        db_path=tmp_path / "test_gw_timeout.db",
        upload_dir=tmp_path / "uploads",
        pc3_mode="remote",
        pc3_base_url="http://pc3.local:8002",
        pc3_auto_start=False,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "Timeout PC3", "location": "Zone B"},
        ).json()["mission_id"]

    gw_timeout = PC3Gateway(settings=settings, transport=httpx.MockTransport(timeout_handler))
    with app.state.session_factory() as db:
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(
                gw_timeout.analyze_structure(
                    db=db,
                    payload=StructureAnalyzeRequest(mission_id=mid),
                )
            )
        assert exc_info.value.status_code == 504

    def shoring_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "mission_id": mid,
                "scene_id": "synthetic_rubble_01",
                "status": "INCOMPLETE",
                "recommended_configuration_id": None,
                "caveats": ["Factor of Safety was not supplied."],
            },
        )

    gw_shoring = PC3Gateway(settings=settings, transport=httpx.MockTransport(shoring_handler))
    with app.state.session_factory() as db:
        shoring = asyncio.run(
            gw_shoring.evaluate_shoring(
                db=db,
                payload=ShoringRequest(mission_id=mid, load_kg=200.0),
            )
        )
    assert shoring.recommended is False
    assert shoring.meets_target_fos is False
    assert shoring.factor_of_safety == 0.0


def test_live_gateway_against_structural_engine_asgi_and_pybullet(tmp_path: Path) -> None:
    from backend.schemas.common import Point3D
    from backend.schemas.structural import ShoringLocation
    from engines.structural.api import app as structural_app

    settings = Settings(
        db_path=tmp_path / "test_live_asgi.db",
        upload_dir=tmp_path / "uploads",
        pc3_mode="remote",
        pc3_base_url="http://pc3.local:8002",
        pc3_auto_start=False,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        mid = client.post(
            "/api/mission",
            json={"title": "Live Structural Integration", "location": "Zone S"},
        ).json()["mission_id"]

    gw = PC3Gateway(
        settings=settings,
        transport=httpx.ASGITransport(app=structural_app),
    )
    with app.state.session_factory() as db:
        analysis = asyncio.run(
            gw.analyze_structure(
                db=db,
                payload=StructureAnalyzeRequest(mission_id=mid, scene_ref="synthetic_rubble_01"),
            )
        )
        assert len(analysis.blocks) == 5
        assert len(analysis.entry_holes) == 1
        assert analysis.entry_holes[0].hole_id == "E1"
        assert any(b.block_id == "B01" and b.classification == BlockClassification.AMBER for b in analysis.blocks)

        shoring = asyncio.run(
            gw.evaluate_shoring(
                db=db,
                payload=ShoringRequest(
                    mission_id=mid,
                    load_kg=200.0,
                    proposed_locations=[
                        ShoringLocation(
                            shoring_id="B04",
                            position=Point3D(x=0.0, y=0.0, z=1.3),
                            capacity_kn=80.0,
                        )
                    ],
                ),
            )
        )
        assert shoring.factor_of_safety > 2.0
        assert shoring.meets_target_fos is True
        assert shoring.recommended is True

    with TestClient(structural_app) as s_client:
        rb = s_client.get("/api/structure/rigid-body-check/synthetic_rubble_01")
        assert rb.status_code == 200
        assert set(rb.json()["displacements_m"]) == {"B01", "B02", "B03", "B04", "B05"}
