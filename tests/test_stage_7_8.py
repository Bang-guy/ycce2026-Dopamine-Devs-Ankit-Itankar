"""Stages 7 & 8 verification tests: full report template and simulated outcome KPIs."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        db_path=tmp_path / "test_stage78.db",
        upload_dir=tmp_path / "uploads",
        pc2_mode="local",
        pc2_auto_start=False,
        pc3_mode="local",
        pc3_auto_start=False,
    )


def test_stage_8_outcomes_metrics_and_stage_7_report(tmp_path: Path) -> None:
    settings = _make_settings(tmp_path)
    app = create_app(settings)

    with TestClient(app) as client:
        res = client.post(
            "/api/mission",
            json={"mission_id": "M_STAGE78", "title": "Outcome Test", "location": "Sector Z"},
        )
        assert res.status_code == 201

        # 1) Record PERSON_FOUND with estimated vs actual coords (auto Euclidean error = 0.5m)
        r1 = client.post(
            "/api/outcomes/M_STAGE78",
            json={
                "zone_id": "ZONE_A",
                "detection_detected": True,
                "estimated_coordinates": {"x": 1.0, "y": 1.0, "z": -2.0},
                "actual_coordinates": {"x": 1.3, "y": 1.4, "z": -2.0},
                "outcome_category": "PERSON_FOUND",
                "people_found_count": 1,
                "data_source": "simulated",
            },
        )
        assert r1.status_code == 201

        # 2) Record NOBODY_THERE (false alarm)
        r2 = client.post(
            "/api/outcomes/M_STAGE78",
            json={
                "zone_id": "ZONE_B",
                "detection_detected": True,
                "distance_error_m": 1.5,
                "outcome_category": "NOBODY_THERE",
                "people_found_count": 0,
                "data_source": "simulated",
            },
        )
        assert r2.status_code == 201

        # 3) Record MISSED_PERSON_FOUND (missed detection)
        r3 = client.post(
            "/api/outcomes/M_STAGE78",
            json={
                "zone_id": "ZONE_C",
                "detection_detected": False,
                "outcome_category": "MISSED_PERSON_FOUND",
                "people_found_count": 2,
                "data_source": "simulated",
            },
        )
        assert r3.status_code == 201
        metrics = r3.json()["metrics"]
        assert metrics["people_rescued"] == 3
        assert metrics["correct_detections"] == 1
        assert metrics["wrong_detections"] == 1
        assert metrics["false_alarms"] == 1
        assert metrics["missed_detections"] == 1
        assert metrics["precision"] == 0.5
        assert metrics["recall"] == 0.5
        assert metrics["mean_localization_error_m"] == 1.0
        assert "SIMULATED" in r3.json()["simulated_notice"]

        # Verify Stage 7 report renders cleanly with Stage 8 simulated banner
        rep = client.get("/api/reports/M_STAGE78")
        assert rep.status_code == 200
        md = rep.json()["markdown"]
        assert "Stage 7 Mission Report" in md
        assert "SIMULATED" in md
        assert "Precision:" in md

        # Verify unified mission stage log records Stage 7 and Stage 8
        stages = client.get("/api/mission/M_STAGE78/stages").json()
        assert "STAGE_7_MISSION_REPORT" in stages["completed_stages"]
        assert "STAGE_8_OUTCOME_FEEDBACK" in stages["completed_stages"]
