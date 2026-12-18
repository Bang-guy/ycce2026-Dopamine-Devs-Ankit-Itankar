from fastapi.testclient import TestClient

from engines.structural.api import app
from engines.structural.scene_loader import load_scenario


client = TestClient(app)


def removal_request() -> dict:
    scene = load_scenario("synthetic_rubble_01")
    return {
        "scene": scene.model_dump(),
        "density_kg_m3": 2400.0,
        "contact_stiffness_n_m": 1_000_000.0,
        "gravity_m_s2": 9.81,
        "applied_loads_n": {"B04": 200.0 * 9.81},
    }


def test_removal_analysis_runs_once_for_every_block():
    response = client.post(
        "/api/structure/analyze-removals",
        json=removal_request(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["analysis_model"] == "1D_VERTICAL_SPRING_NETWORK_SURROGATE"
    assert set(body["baseline_displacements_m"]) == {
        "B01",
        "B02",
        "B03",
        "B04",
        "B05",
    }
    assert [case["removed_block_id"] for case in body["removals"]] == [
        "B01",
        "B02",
        "B03",
        "B04",
        "B05",
    ]
    assert body["removals"][0]["status"] == "NO_LOAD_PATH"
    assert body["removals"][0]["disconnected_block_ids"] == [
        "B02",
        "B03",
        "B04",
    ]
    assert body["removals"][0]["max_displacement_change_m"] is None
    assert all(
        case["status"] == "SOLVED"
        for case in body["removals"][1:]
    )
    assert all(
        case["max_displacement_change_m"] is not None
        and case["is_keystone"] is not None
        for case in body["removals"][1:]
    )


def test_removing_the_only_block_returns_no_remaining_blocks():
    request = removal_request()
    request["scene"]["blocks"] = [
        {
            "id": "ONLY",
            "center": {"x": 0.0, "y": 0.0, "z": 0.25},
            "dimensions_m": [0.5, 0.5, 0.5],
            "support_ids": ["ground"],
        }
    ]
    request["applied_loads_n"] = {}

    response = client.post("/api/structure/analyze-removals", json=request)

    assert response.status_code == 200
    assert response.json()["removals"][0]["status"] == "NO_REMAINING_BLOCKS"
    assert response.json()["removals"][0]["max_displacement_change_m"] is None


def test_baseline_without_a_ground_load_path_is_rejected():
    request = removal_request()
    request["scene"]["blocks"][1]["support_ids"] = []
    request["scene"]["blocks"][3]["support_ids"] = ["B03"]

    response = client.post("/api/structure/analyze-removals", json=request)

    assert response.status_code == 422
    assert "B02" in response.json()["detail"]


def test_additional_load_for_unknown_block_is_rejected():
    request = removal_request()
    request["applied_loads_n"] = {"UNKNOWN": 100.0}

    response = client.post("/api/structure/analyze-removals", json=request)

    assert response.status_code == 422
    assert "unknown blocks" in " ".join(
        error["msg"] for error in response.json()["detail"]
    )


def test_invalid_contact_stiffness_is_rejected():
    request = removal_request()
    request["contact_stiffness_n_m"] = 0.0

    response = client.post("/api/structure/analyze-removals", json=request)

    assert response.status_code == 422


def test_duplicate_support_links_are_rejected():
    request = removal_request()
    request["scene"]["blocks"][1]["support_ids"] = ["B01", "B01"]

    response = client.post("/api/structure/analyze-removals", json=request)

    assert response.status_code == 422
    details = " ".join(error["msg"] for error in response.json()["detail"])
    assert "support IDs must be unique" in details


def test_sequential_removal_plan_rechecks_each_step():
    scene = removal_request()["scene"]
    response = client.post(
        "/api/structure/removal-plan",
        json={
            "scene": scene,
            "density_kg_m3": 2400.0,
            "contact_stiffness_n_m": 1_000_000.0,
            "gravity_m_s2": 9.81,
            "load_kg": 200.0,
            "prop_capacity_kn": 60.0,
            "candidate_block_ids": ["B04", "B02", "B01"],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["fos_before"] is not None
    assert len(body["steps"]) >= 1
    assert any(not step["stable"] for step in body["steps"])
