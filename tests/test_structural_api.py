from fastapi.testclient import TestClient

from engines.structural.api import app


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
