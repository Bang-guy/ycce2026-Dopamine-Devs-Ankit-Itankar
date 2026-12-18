"""Stage 3 & 4 verification tests: zone survey statuses, NOT_CLEARED rule, and 3D ellipsoid."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.database.db import yield_session
from backend.main import create_app
from backend.schemas.detection import DetectionAnalyzeRequest
from backend.services.pc2_gateway import PC2Gateway

LIFE_DIR = Path(__file__).resolve().parent.parent / "life ditection"
if str(LIFE_DIR) not in sys.path:
    sys.path.insert(0, str(LIFE_DIR))

import service as pc2_service  # noqa: E402


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        db_path=tmp_path / "test_stages34.db",
        upload_dir=tmp_path / "uploads",
        pc2_mode="local",
        pc2_auto_start=False,
        pc3_mode="local",
        pc3_auto_start=False,
    )


def test_stages_3_and_4_tdoa_and_decoy(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    app = create_app(settings)
    pc2_transport = httpx.ASGITransport(app=pc2_service.app)

    with TestClient(app) as client:
        mission = client.post(
            "/api/mission",
            json={"mission_id": "M_STAGE34", "title": "Survey Test", "location": "Sector A"},
        )
        assert mission.status_code == 201

        db_gen = yield_session(app.state.session_factory)
        db = next(db_gen)
        try:
            gateway = PC2Gateway(settings=settings, transport=pc2_transport)

            # 1) Non-decoy localized impulse -> POTENTIAL_DETECTION + Stage 4 ellipsoid + NOT_CLEARED
            res_impulse = asyncio.run(
                gateway.analyze_detection(
                    db=db,
                    payload=DetectionAnalyzeRequest(
                        mission_id="M_STAGE34",
                        zone_id="ZONE_A",
                        recording_ref="preset:tdoa_impulse",
                    ),
                )
            )
            assert res_impulse.detected is False
            assert res_impulse.survey_status.value == "POTENTIAL_DETECTION"
            assert res_impulse.zone_clearance == "NOT_CLEARED"
            assert res_impulse.zone_id == "ZONE_A"
            assert res_impulse.confidence is None
            assert res_impulse.coordinates is not None
            assert res_impulse.uncertainty_ellipsoid_m is not None
            assert res_impulse.uncertainty_ellipsoid_m.x >= 0.0

            # 2) Generator decoy -> NO_DETECTION + decoy_rejected + NOT_CLEARED
            res_decoy = asyncio.run(
                gateway.analyze_detection(
                    db=db,
                    payload=DetectionAnalyzeRequest(
                        mission_id="M_STAGE34",
                        zone_id="ZONE_B",
                        recording_ref="preset:generator_decoy",
                    ),
                )
            )
            assert res_decoy.detected is False
            assert res_decoy.decoy_rejected is True
            assert res_decoy.survey_status.value == "NO_DETECTION"
            assert res_decoy.zone_clearance == "NOT_CLEARED"
        finally:
            db.close()

        stages_resp = client.get("/api/mission/M_STAGE34/stages")
        assert stages_resp.status_code == 200
        stages_data = stages_resp.json()
        assert "STAGE_3_SENSOR_SURVEY" in stages_data["completed_stages"]
        assert "STAGE_4_LOCALIZATION" in stages_data["completed_stages"]
        assert stages_data["stages"][0]["data_source"] == "simulated"
