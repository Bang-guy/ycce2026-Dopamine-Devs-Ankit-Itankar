"""FastAPI integration tests for the PC 2 service adapter."""

import sys
import unittest
from pathlib import Path

import numpy as np

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR))

try:
    from fastapi.testclient import TestClient
    import service
except ImportError as exc:
    raise unittest.SkipTest(f"FastAPI test dependencies unavailable: {exc}")


class PC2ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(service.app)

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["engine"], "life_detection")

    def test_analyze_rejects_channel_sensor_mismatch(self):
        response = self.client.post("/analyze", json={
            "mission_id": "TEST",
            "channels": [[0.0, 0.0]],
            "sampling_rate_hz": 1000.0,
            "sensors": [
                {"sensor_id": "S1", "x": 0, "y": 0, "z": 0},
            ],
        })
        self.assertEqual(response.status_code, 422)

    def test_analyze_generator_decoy_never_reports_confirmed_life(self):
        rate = 1000.0
        time = np.arange(4096) / rate
        generator = (
            0.8 * np.sin(2 * np.pi * 50 * time)
            + 0.25 * np.sin(2 * np.pi * 100 * time)
        )
        sensors = [
            {"sensor_id": "S1", "x": 0, "y": 0, "z": 0},
            {"sensor_id": "S2", "x": 2, "y": 0, "z": 0},
            {"sensor_id": "S3", "x": 0, "y": 2, "z": 0},
            {"sensor_id": "S4", "x": 0.5, "y": 0.5, "z": 1.5},
        ]
        channels = np.column_stack([generator] * 4).tolist()
        response = self.client.post("/analyze", json={
            "mission_id": "DECOY",
            "channels": channels,
            "sampling_rate_hz": rate,
            "propagation_velocity_mps": 1800,
            "sensors": sensors,
            "synthetic_data": True,
        })
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertFalse(result["detected"])
        self.assertEqual(result["confidence"], None)
        self.assertIsNone(result["coordinates"])


if __name__ == "__main__":
    unittest.main()
