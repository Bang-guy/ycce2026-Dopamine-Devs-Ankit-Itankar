"""Synthetic, dependency-light ingestion tests for life_ingestion.py."""

import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR))
import life_ingestion


class LifeIngestionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.multi = np.column_stack(
            (
                np.sin(2 * np.pi * 5 * np.arange(200) / 100),
                np.cos(2 * np.pi * 5 * np.arange(200) / 100),
            )
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_csv_with_time_header_and_multi_channel(self):
        path = self.root / "synthetic.csv"
        time = np.arange(len(self.multi)) / 100
        np.savetxt(path, np.column_stack((time, self.multi)), delimiter=",",
                   header="time,ch1,ch2", comments="")
        result = life_ingestion.ingest_signal(path, sampling_rate_hz=100)
        np.testing.assert_allclose(result.data, self.multi)
        self.assertEqual(result.channel_count, 2)

    def test_npy_and_npz(self):
        npy_path = self.root / "synthetic.npy"
        np.save(npy_path, self.multi)
        result = life_ingestion.ingest_signal(npy_path, sampling_rate_hz=100)
        np.testing.assert_allclose(result.data, self.multi)

        npz_path = self.root / "synthetic.npz"
        np.savez(npz_path, channels=self.multi, sampling_rate_hz=np.array([100]))
        result = life_ingestion.ingest_signal(npz_path)
        np.testing.assert_allclose(result.data, self.multi)

    def test_mono_and_multi_channel_wav(self):
        path = self.root / "synthetic.wav"
        pcm = np.round(self.multi * 12000).astype("<i2")
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(2)
            wav.setsampwidth(2)
            wav.setframerate(100)
            wav.writeframes(pcm.tobytes())

        result = life_ingestion.ingest_signal(path)
        self.assertEqual(result.sampling_rate_hz, 100)
        self.assertEqual(result.channel_count, 2)
        self.assertEqual(result.sample_count, 200)

    def test_channel_layout_and_expected_channels(self):
        path = self.root / "layout.npy"
        np.save(path, self.multi.T)
        result = life_ingestion.ingest_signal(
            path, sampling_rate_hz=100, layout="channels_samples",
            expected_channels=2,
        )
        np.testing.assert_allclose(result.data, self.multi)

    def test_invalid_values_and_channel_mismatch_are_rejected(self):
        with self.assertRaises(life_ingestion.InvalidRecordingError):
            life_ingestion.validate_signal([1.0, np.nan], 100)

        path = self.root / "bad.csv"
        path.write_text("time,ch1,ch2\n0,1,not-a-number\n", encoding="utf-8")
        with self.assertRaises(life_ingestion.InvalidRecordingError):
            life_ingestion.ingest_signal(path, sampling_rate_hz=100)

        with self.assertRaises(life_ingestion.InvalidRecordingError):
            life_ingestion.ingest_signal(
                self.root / "missing.npy", sampling_rate_hz=100
            )

    def test_expected_channel_mismatch_is_rejected(self):
        path = self.root / "mismatch.npy"
        np.save(path, self.multi)
        with self.assertRaises(life_ingestion.InvalidRecordingError):
            life_ingestion.ingest_signal(
                path, sampling_rate_hz=100, expected_channels=1
            )


if __name__ == "__main__":
    unittest.main()
