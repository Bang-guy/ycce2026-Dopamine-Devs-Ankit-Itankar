"""Stages 2, 5, and 6 verification tests: pre-check, victim re-analysis, removal order & FoS."""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.database.db import yield_session
from backend.main import create_app
from backend.schemas.common import Point3D
from backend.schemas.routing import RoutePlanRequest
from backend.schemas.structural import (
    RemovalPlanRequest,
    ShoringLocation,
    ShoringRequest,
    StructureAnalyzeRequest,
)
from backend.services.pc3_gateway import PC3Gateway
from engines.structural.api import app as pc3_app


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        db_path=tmp_path / "test_stages256.db",
        upload_dir=tmp_path / "uploads",
        pc2_mode="local",
        pc2_auto_start=False,
        pc3_mode="local",
        pc3_auto_start=False,
    )


def test_stages_2_5_6_structural_loop(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    app = create_app(settings)
    pc3_transport = httpx.ASGITransport(app=pc3_app)

    with TestClient(app) as client:
        res = client.post(
            "/api/mission",
            json={"mission_id": "M_STAGE256", "title": "Struct Loop", "location": "Zone A"},
        )
        assert res.status_code == 201

        db_gen = yield_session(app.state.session_factory)
        db = next(db_gen)
        try:
            gateway = PC3Gateway(settings=settings, transport=pc3_transport)

            # Stage 2: Pre-check
            pre = asyncio.run(
                gateway.analyze_structure(
                    db=db,
                    payload=StructureAnalyzeRequest(
                        mission_id="M_STAGE256",
                        zone_id="ZONE_A",
                        scene_ref="synthetic_rubble_01",
                    ),
                )
            )
            assert pre.stage.value == "STAGE_2_PRECHECK"
            assert isinstance(pre.safe_sensor_zones, list)
            # B01 is AMBER on synthetic_rubble_01 and must never appear in safe_sensor_zones
            assert "B01" not in pre.safe_sensor_zones

            # Stage 5: Victim-target re-analysis near (1.0, 1.0, 0.5)
            recheck = asyncio.run(
                gateway.analyze_structure(
                    db=db,
                    payload=StructureAnalyzeRequest(
                        mission_id="M_STAGE256",
                        zone_id="ZONE_A",
                        scene_ref="synthetic_rubble_01",
                        victim_target=Point3D(x=1.0, y=1.0, z=0.5),
                        target_radius_m=2.5,
                    ),
                )
            )
            assert recheck.stage.value == "STAGE_5_VICTIM_REANALYSIS"
            assert recheck.victim_target is not None
            assert len(recheck.reclassified_keystones) >= 1

            # Stage 6: Shoring with fos_before & fos_after
            shoring = asyncio.run(
                gateway.evaluate_shoring(
                    db=db,
                    payload=ShoringRequest(
                        mission_id="M_STAGE256",
                        load_kg=200.0,
                        proposed_locations=[
                            ShoringLocation(
                                shoring_id="B04",
                                position=Point3D(x=0.8, y=2.6, z=0.45),
                                capacity_kn=80.0,
                            )
                        ],
                    ),
                )
            )
            assert shoring.fos_before is not None
            assert shoring.fos_after is not None and shoring.fos_after >= 2.0
            assert shoring.meets_target_fos is True

            # Stage 6: Sequential removal with stability re-check after each step
            removal = asyncio.run(
                gateway.plan_removal_sequence(
                    db=db,
                    payload=RemovalPlanRequest(
                        mission_id="M_STAGE256",
                        scene_ref="synthetic_rubble_01",
                        candidate_block_ids=["B03", "B02"],
                    ),
                )
            )
            assert removal.stage.value == "STAGE_6_EXTRACTION_PLAN"
            assert len(removal.steps) >= 1
            assert removal.fos_before is not None
        finally:
            db.close()

        # Verify persisted GET /api/structure/removal-plan + Stage 6 route + mission stage timeline
        get_rem = client.get("/api/structure/removal-plan?mission_id=M_STAGE256")
        assert get_rem.status_code == 200

        route_resp = client.post(
            "/api/routes",
            json=RoutePlanRequest(
                mission_id="M_STAGE256",
                entry_hole_id="EH_NORTH",
                target=Point3D(x=1.5, y=1.5, z=0.5),
            ).model_dump(),
        )
        assert route_resp.status_code == 201

        stages_resp = client.get("/api/mission/M_STAGE256/stages")
        assert stages_resp.status_code == 200
        completed = stages_resp.json()["completed_stages"]
        assert "STAGE_2_PRECHECK" in completed
        assert "STAGE_5_VICTIM_REANALYSIS" in completed
        assert "STAGE_6_EXTRACTION_PLAN" in completed
