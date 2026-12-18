"""Synthetic, rule-only tests for potential-life screening.

No test here claims human detection or reports fabricated accuracy.
"""

import sys
import unittest
from pathlib import Path

import numpy as np

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR))
import life_detection
import noice_reduction


class LifeDetectionTests(unittest.TestCase):
    def setUp(self):
        self.rate = 1000.0
        self.time = np.arange(4096) / self.rate
        self.rng = np.random.default_rng(2026)

    def process(self, signal):
        return noice_reduction.process_signals(
            signal, self.rate, bandpass_hz=None
        )

    def test_empty_rubble_generator_is_rejected_not_confirmed(self):
        generator = (
            0.8 * np.sin(2 * np.pi * 50 * self.time)
            + 0.25 * np.sin(2 * np.pi * 100 * self.time)
            + 0.02 * self.rng.normal(size=self.time.size)
        )
        result = life_detection.screen_potential_life(
            generator, self.rate, processed=self.process(generator)
        ).to_dict()
        self.assertEqual(result["detection_status"], "REJECTED")
        self.assertIn("MECHANICAL", result["rejection_reason"])
        self.assertFalse(result["confirmed_life"])

    def test_floodwater_broadband_noise_is_rejected(self):
        floodwater = self.rng.normal(size=self.time.size)
        result = life_detection.screen_potential_life(
            floodwater, self.rate, processed=self.process(floodwater)
        ).to_dict()
        self.assertEqual(result["detection_status"], "REJECTED")
        self.assertIn("FLOODWATER", result["rejection_reason"])
        self.assertFalse(result["confirmed_life"])

    def test_environmental_disturbance_is_rejected(self):
        environmental = (
            0.3 * np.sin(2 * np.pi * 3 * self.time)
            + 0.02 * self.rng.normal(size=self.time.size)
        )
        result = life_detection.screen_potential_life(
            environmental, self.rate, processed=self.process(environmental)
        ).to_dict()
        self.assertEqual(result["detection_status"], "REJECTED")
        self.assertIn("ENVIRONMENTAL", result["rejection_reason"])

    def test_mixed_ambiguous_signal_is_amber_not_confirmed(self):
        mixed = (
            0.35 * np.sin(2 * np.pi * 40 * self.time)
            + 0.25 * np.sin(2 * np.pi * 120 * self.time)
            + 0.15 * np.sin(2 * np.pi * 260 * self.time)
        )
        result = life_detection.screen_potential_life(
            mixed, self.rate, processed=self.process(mixed)
        ).to_dict()
        self.assertIn(result["detection_status"], ("AMBER", "UNKNOWN"))
        self.assertIsNone(result["confidence"])
        self.assertFalse(result["confirmed_life"])

    def test_short_signal_is_unknown(self):
        short = np.sin(2 * np.pi * 40 * np.arange(50) / self.rate)
        processed = self.process(short)
        result = life_detection.screen_potential_life(
            short, self.rate, processed=processed
        ).to_dict()
        self.assertEqual(result["detection_status"], "UNKNOWN")

    def test_multi_channel_features_and_quality(self):
        channels = np.column_stack(
            (self.rng.normal(size=self.time.size), self.rng.normal(size=self.time.size))
        )
        processed = self.process(channels)
        features = life_detection.extract_features(processed)
        self.assertEqual(features["channel_count"], 2)
        self.assertEqual(len(features["per_channel"]), 2)
        self.assertIn("dominant_frequency_hz", features["per_channel"][0])


if __name__ == "__main__":
    unittest.main()
