import json

from fastapi.testclient import TestClient

from engines.structural.api import app
from engines.structural import scene_loader
from engines.structural.geometry import scene_to_mesh


client = TestClient(app)


def rubble_scene(block_count: int = 1) -> dict:
    blocks = [
        {
            "id": f"B{i + 1}",
            "center": {"x": i, "y": 0, "z": 0},
            "dimensions_m": [0.5, 0.5, 0.5],
            "support_ids": ["ground"] if i == 0 else [],
        }
        for i in range(block_count)
    ]
    return {
        "mission_id": "MISSION-001",
        "scene_id": "SCENE-001",
        "blocks": blocks,
    }


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["engine"] == "structural-intelligence"


def test_keystone_threshold_is_over_five_centimetres():
    response = client.post(
        "/api/structure/analyze",
        json={
            "scene": rubble_scene(),
            "simulated_displacements_m": {"B1": 0.051},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["keystone_ids"] == ["B1"]
    assert body["blocks"][0]["classification"] == "RED"


def test_missing_displacement_is_amber():
    response = client.post(
        "/api/structure/analyze",
        json={"scene": rubble_scene(), "simulated_displacements_m": {}},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "INCOMPLETE"
    assert body["blocks"][0]["classification"] == "AMBER"


def test_shoring_recommends_only_fos_two_or_higher():
    response = client.post(
        "/api/structure/shoring",
        json={
            "mission_id": "MISSION-001",
            "scene_id": "SCENE-001",
            "configurations": [
                {
                    "block_id": "B1",
                    "configuration_id": "SHORE-A",
                    "factor_of_safety": 1.8,
                },
                {
                    "block_id": "B1",
                    "configuration_id": "SHORE-B",
                    "factor_of_safety": 2.1,
                },
            ],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "EVALUATED"
    assert body["recommended_configuration_id"] == "SHORE-B"


def test_synthetic_scenario_endpoint_returns_validated_scene():
    response = client.get("/api/structure/scenarios/synthetic_rubble_01")

    assert response.status_code == 200
    body = response.json()
    assert body["scene_id"] == "synthetic_rubble_01"
    assert body["mission_id"] == "DEMO-MISSION-001"
    assert [block["id"] for block in body["blocks"]] == [
        "B01",
        "B02",
        "B03",
        "B04",
        "B05",
    ]


def test_unknown_scenario_returns_not_found():
    response = client.get("/api/structure/scenarios/not-a-real-scene")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_invalid_scenario_geometry_returns_validation_error(tmp_path, monkeypatch):
    scenario = rubble_scene()
    scenario["scene_id"] = "invalid_scene"
    scenario["blocks"][0]["dimensions_m"] = [1.0, 0.0, 1.0]
    scenario_dir = tmp_path / "scenarios"
    scenario_dir.mkdir()
    (scenario_dir / "invalid_scene.json").write_text(
        json.dumps(scenario),
        encoding="utf-8",
    )
    monkeypatch.setattr(scene_loader, "SCENARIOS_DIR", scenario_dir)

    response = client.get("/api/structure/scenarios/invalid_scene")

    assert response.status_code == 422
    assert "dimensions must be finite values greater than zero" in response.json()["detail"]


def test_rubble_scene_rejects_unknown_support_reference():
    scene = rubble_scene()
    scene["blocks"][0]["support_ids"] = ["MISSING"]

    response = client.post(
        "/api/structure/analyze",
        json={"scene": scene, "simulated_displacements_m": {}},
    )

    assert response.status_code == 422
    details = " ".join(error["msg"] for error in response.json()["detail"])
    assert "unknown supports" in details


def test_synthetic_scene_builds_one_mesh_per_block():
    scene = scene_loader.load_scenario("synthetic_rubble_01")

    mesh_scene = scene_to_mesh(scene)

    expected_ids = {block.id for block in scene.blocks}
    assert set(mesh_scene.geometry) == expected_ids
    assert mesh_scene.metadata["mission_id"] == scene.mission_id
    assert mesh_scene.metadata["units"] == "m"


def test_block_mesh_bounds_match_center_and_dimensions():
    scene = scene_loader.load_scenario("synthetic_rubble_01")
    mesh_scene = scene_to_mesh(scene)

    for block in scene.blocks:
        mesh = mesh_scene.geometry[block.id]
        center = [block.center.x, block.center.y, block.center.z]
        expected_bounds = [
            [c - dimension / 2 for c, dimension in zip(center, block.dimensions_m)],
            [c + dimension / 2 for c, dimension in zip(center, block.dimensions_m)],
        ]
        actual_bounds = mesh.bounds.tolist()

        assert all(
            abs(actual - expected) < 1e-6
            for actual_row, expected_row in zip(actual_bounds, expected_bounds)
            for actual, expected in zip(actual_row, expected_row)
        )
        assert mesh.metadata["block_id"] == block.id
