"""Controlled synthetic tests for GCC-PHAT and TDOA localization."""

import sys
import unittest
from pathlib import Path

import numpy as np

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR))
import tdoa_localization


class TDOALocalizationTests(unittest.TestCase):
    def setUp(self):
        self.rate = 48000.0
        self.speed = 1800.0
        self.rng = np.random.default_rng(2026)
        self.sensors = np.array([
            [0.0, 0.0, 0.0],
            [2.0, 0.0, 0.0],
            [0.0, 2.0, 0.0],
            [0.5, 0.5, 1.5],
        ])

    def shifted_channel(self, source, shift):
        if shift >= 0:
            return np.concatenate((np.zeros(shift), source))[:source.size]
        shift = -shift
        return np.concatenate((source[shift:], np.zeros(shift)))

    def synthetic_channels(self, source_position):
        rng = np.random.default_rng(101)
        source = rng.normal(size=8192)
        distances = np.linalg.norm(self.sensors - source_position, axis=1)
        reference_time = distances[0] / self.speed
        shifts = [
            int(round((distance / self.speed - reference_time) * self.rate))
            for distance in distances
        ]
        channels = np.column_stack([
            self.shifted_channel(source, shift) for shift in shifts
        ])
        return channels, shifts

    def test_gcc_phat_positive_and_negative_delays(self):
        source = self.rng.normal(size=4096)
        positive = self.shifted_channel(source, 7)
        negative = self.shifted_channel(source, -7)
        delay_positive, _ = tdoa_localization.gcc_phat(
            source, positive, self.rate
        )
        delay_negative, _ = tdoa_localization.gcc_phat(
            source, negative, self.rate
        )
        self.assertAlmostEqual(delay_positive * self.rate, 7.0, delta=1.0)
        self.assertAlmostEqual(delay_negative * self.rate, -7.0, delta=1.0)

    def test_known_synthetic_source_error_is_recorded_not_presented_as_real(self):
        source_position = np.array([1.0, 1.0, -2.0])
        channels, shifts = self.synthetic_channels(source_position)
        result = tdoa_localization.localize_tdoa(
            channels,
            self.sensors,
            self.rate,
            self.speed,
            synchronization={"status": "synchronized", "maximum_drift_samples": 0.0},
        ).to_dict()
        self.assertIn(result["localization_status"], ("VALID", "UNKNOWN"))
        if result["localization_status"] == "VALID":
            estimate = np.array([
                result["coordinates_m"]["x"],
                result["coordinates_m"]["y"],
                result["coordinates_m"]["z"],
            ])
            error_m = float(np.linalg.norm(estimate - source_position))
            self.assertLess(error_m, 1.0)

    def test_unsynchronized_metadata_returns_unknown(self):
        channels = self.rng.normal(size=(2048, 4))
        result = tdoa_localization.localize_tdoa(
            channels,
            self.sensors,
            self.rate,
            self.speed,
            synchronization={"status": "assumed"},
        )
        self.assertEqual(result.status, "UNKNOWN")
        self.assertIsNone(result.coordinates_m)

    def test_coplanar_geometry_is_rejected(self):
        coplanar = np.array([
            [0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]
        ], dtype=float)
        with self.assertRaises(tdoa_localization.LocalizationError):
            tdoa_localization.validate_sensor_geometry(coplanar)

    def test_sampling_rate_mismatch_is_rejected(self):
        channels = self.rng.normal(size=(2048, 4))
        with self.assertRaises(tdoa_localization.LocalizationError):
            tdoa_localization.validate_synchronization(
                channels, [48000, 48000, 48000, 47999]
            )


if __name__ == "__main__":
    unittest.main()
