"""Synthetic tests for PC 2 signal processing (no classification or localization)."""

import sys
import unittest
from pathlib import Path

import numpy as np

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR))
import noice_reduction


class SignalProcessingTests(unittest.TestCase):
    def setUp(self):
        self.rate = 1000.0
        self.time = np.arange(4096) / self.rate
        rng = np.random.default_rng(2026)
        self.environmental = (
            0.3 * np.sin(2 * np.pi * 3 * self.time)
            + 0.1 * rng.normal(size=self.time.size)
        )
        self.generator = (
            0.8 * np.sin(2 * np.pi * 50 * self.time)
            + 0.25 * np.sin(2 * np.pi * 100 * self.time)
            + 0.05 * rng.normal(size=self.time.size)
        )
        self.floodwater = rng.normal(size=self.time.size)
        self.mixed = (
            0.35 * np.sin(2 * np.pi * 40 * self.time)
            + 0.25 * np.sin(2 * np.pi * 120 * self.time)
            + 0.15 * np.sin(2 * np.pi * 260 * self.time)
            + 0.05 * rng.normal(size=self.time.size)
        )

    def test_normalization_is_channel_independent(self):
        channels = np.column_stack((self.environmental, self.generator))
        normalized = noice_reduction.normalize_signals(channels)
        np.testing.assert_allclose(np.mean(normalized, axis=0), 0.0, atol=1e-12)
        np.testing.assert_allclose(np.std(normalized, axis=0), 1.0, atol=1e-12)

    def test_channel_specific_bandpass_is_supported(self):
        channels = np.column_stack((self.generator, self.mixed))
        filtered = noice_reduction.process_signals(
            channels,
            self.rate,
            normalization="zscore",
            bandpass_hz=[(20.0, 90.0), (100.0, 220.0)],
        )
        self.assertEqual(filtered.filtered.shape, channels.shape)
        self.assertEqual(filtered.sampling_rate_hz, self.rate)
        self.assertEqual(filtered.parameters["bandpass_hz"][0][0], 20.0)

    def test_environment_generator_flood_and_mixed_signals(self):
        channels = np.column_stack(
            (self.environmental, self.generator, self.floodwater, self.mixed)
        )
        bands = [(1.0, 10.0), (40.0, 110.0), (15.0, 300.0), (30.0, 300.0)]
        result = noice_reduction.process_signals(
            channels, self.rate, bandpass_hz=bands, spectral_noise=True
        )
        self.assertEqual(result.normalized.shape, channels.shape)
        self.assertEqual(result.denoised.shape, channels.shape)
        self.assertEqual(result.fft_magnitude.shape[1], channels.shape[1])
        self.assertEqual(len(result.time_features["rms"]), channels.shape[1])

    def test_fft_reports_mixed_frequencies(self):
        frequencies, magnitude = noice_reduction.fft_analysis(
            self.mixed, self.rate
        )
        dominant = frequencies[np.argmax(magnitude[:, 0])]
        self.assertAlmostEqual(dominant, 40.0, delta=1.0)

    def test_spectrogram_and_quality_metadata(self):
        result = noice_reduction.process_signals(
            self.mixed, self.rate, bandpass_hz=None
        )
        self.assertGreater(result.spectrogram_times_s.size, 0)
        self.assertGreater(result.spectrogram_frequencies_hz.size, 0)
        self.assertEqual(result.spectrogram.shape[2], 1)
        self.assertEqual(result.quality["channel_count"], 1)

    def test_wavelet_is_safe_when_unavailable_or_disabled(self):
        if not noice_reduction.PYWT_AVAILABLE:
            with self.assertRaises(noice_reduction.ProcessingError):
                noice_reduction.wavelet_denoise(self.mixed)

    def test_invalid_and_short_signals_are_rejected_safely(self):
        with self.assertRaises(noice_reduction.ProcessingError):
            noice_reduction.normalize_signals([1.0, np.nan])
        with self.assertRaises(noice_reduction.ProcessingError):
            noice_reduction.bandpass_filter(
                np.ones((8, 1)), 1000.0, 400.0, 600.0
            )

    def test_normalization_methods_and_near_constant_channel(self):
        channels = np.column_stack((
            np.array([10.0, 12.0, 14.0, 16.0]),
            np.ones(4) * 5.0,
        ))
        zscore = noice_reduction.normalize_signals(channels, "zscore")
        np.testing.assert_allclose(zscore[:, 0].mean(), 0.0, atol=1e-12)
        np.testing.assert_allclose(zscore[:, 0].std(), 1.0, atol=1e-12)
        np.testing.assert_allclose(zscore[:, 1], np.zeros(4))

        robust = noice_reduction.normalize_signals(channels[:1, :], "robust")
        peak = noice_reduction.normalize_signals(channels, "peak")
        rms = noice_reduction.normalize_signals(channels, "rms")
        self.assertEqual(robust.shape, (1, 2))
        self.assertTrue(np.all(np.isfinite(peak)))
        self.assertTrue(np.all(np.isfinite(rms)))

    def test_scipy_butterworth_passband_and_stopband(self):
        if not noice_reduction.SCIPY_AVAILABLE:
            self.skipTest("SciPy is unavailable")
        time = np.arange(8192) / self.rate
        pass_signal = np.sin(2 * np.pi * 100 * time)
        stop_signal = np.sin(2 * np.pi * 300 * time)
        output_pass = noice_reduction.bandpass_filter(
            pass_signal, self.rate, 40.0, 150.0, order=4
        ).reshape(-1)
        output_stop = noice_reduction.bandpass_filter(
            stop_signal, self.rate, 40.0, 150.0, order=4
        ).reshape(-1)

        pass_rms = np.sqrt(np.mean(output_pass ** 2))
        stop_rms = np.sqrt(np.mean(output_stop ** 2))
        self.assertGreater(pass_rms, 0.1)
        self.assertLess(stop_rms, pass_rms * 0.2)
        self.assertEqual(output_pass.shape, pass_signal.shape)
        self.assertTrue(np.all(np.isfinite(output_pass)))
        self.assertTrue(np.all(np.isfinite(output_stop)))

    def test_numpy_fft_fallback(self):
        original = noice_reduction.SCIPY_AVAILABLE
        noice_reduction.SCIPY_AVAILABLE = False
        try:
            time = np.arange(4096) / self.rate
            signal = (
                np.sin(2 * np.pi * 100 * time)
                + np.sin(2 * np.pi * 300 * time)
            )
            output = noice_reduction.bandpass_filter(
                signal, self.rate, 40.0, 150.0, order=4
            ).reshape(-1)
        finally:
            noice_reduction.SCIPY_AVAILABLE = original

        frequencies = np.fft.rfftfreq(signal.size, d=1.0 / self.rate)
        in_passband = (frequencies >= 40) & (frequencies <= 150)
        out_stopband = (frequencies >= 250) & (frequencies <= 350)
        output_spectrum = np.abs(np.fft.rfft(output))
        self.assertGreater(
            output_spectrum[in_passband].max(),
            output_spectrum[out_stopband].max() * 10,
        )
        self.assertEqual(output.shape, signal.shape)
        self.assertTrue(np.all(np.isfinite(output)))

    def test_spectral_noise_reduction_is_finite_and_conservative(self):
        rng = np.random.default_rng(44)
        time = np.arange(8192) / self.rate
        clean = 0.8 * np.sin(2 * np.pi * 100 * time)
        noisy = clean + 0.2 * rng.normal(size=time.size)
        output = noice_reduction.spectral_noise_reduction(
            noisy, self.rate, noise_fraction=0.10
        ).reshape(-1)

        noisy_rms = np.sqrt(np.mean(noisy ** 2))
        output_rms = np.sqrt(np.mean(output ** 2))
        clean_rms = np.sqrt(np.mean(clean ** 2))
        self.assertEqual(output.shape, noisy.shape)
        self.assertTrue(np.all(np.isfinite(output)))
        self.assertLess(output_rms, noisy_rms)
        self.assertGreater(output_rms, clean_rms * 0.5)

    def test_clean_and_noisy_input_output_quality_metrics(self):
        rng = np.random.default_rng(45)
        time = np.arange(4096) / self.rate
        clean = 0.5 * np.sin(2 * np.pi * 100 * time)
        noisy = clean + 0.15 * rng.normal(size=time.size)

        clean_result = noice_reduction.process_signals(
            clean, self.rate, bandpass_hz=(40.0, 150.0)
        )
        noisy_result = noice_reduction.process_signals(
            noisy, self.rate, bandpass_hz=(40.0, 150.0)
        )
        clean_output = clean_result.denoised[:, 0]
        noisy_output = noisy_result.denoised[:, 0]

        clean_rms = np.sqrt(np.mean(clean_output ** 2))
        noisy_output_rms = np.sqrt(np.mean(noisy_output ** 2))
        normalized_noisy_rms = np.sqrt(np.mean(
            noice_reduction.normalize_signals(noisy)[:, 0] ** 2
        ))

        self.assertTrue(np.all(np.isfinite(clean_output)))
        self.assertTrue(np.all(np.isfinite(noisy_output)))
        self.assertEqual(clean_output.shape, clean.shape)
        self.assertEqual(noisy_output.shape, noisy.shape)
        self.assertGreater(clean_rms, 0.1)
        self.assertGreater(noisy_output_rms, 0.1)
        self.assertLess(noisy_output_rms, normalized_noisy_rms)

    def test_pywavelets_denoising_branch_when_available(self):
        if not noice_reduction.PYWT_AVAILABLE:
            self.skipTest("PyWavelets is unavailable")
        rng = np.random.default_rng(46)
        time = np.arange(4096) / self.rate
        noisy = np.sin(2 * np.pi * 100 * time) + 0.25 * rng.normal(size=time.size)
        output = noice_reduction.wavelet_denoise(noisy, wavelet="db4")
        self.assertEqual(output.shape, (noisy.size, 1))
        self.assertTrue(np.all(np.isfinite(output)))

    def test_optional_dependencies_unavailable(self):
        original_scipy = noice_reduction.SCIPY_AVAILABLE
        original_pywt = noice_reduction.PYWT_AVAILABLE
        try:
            noice_reduction.SCIPY_AVAILABLE = False
            noice_reduction.PYWT_AVAILABLE = False
            time = np.arange(4096) / self.rate
            fallback = noice_reduction.bandpass_filter(
                np.sin(2 * np.pi * 100 * time),
                self.rate,
                40.0,
                150.0,
            )
            self.assertTrue(np.all(np.isfinite(fallback)))
            with self.assertRaises(noice_reduction.ProcessingError):
                noice_reduction.wavelet_denoise(
                    np.sin(2 * np.pi * 100 * time)
                )
        finally:
            noice_reduction.SCIPY_AVAILABLE = original_scipy
            noice_reduction.PYWT_AVAILABLE = original_pywt


if __name__ == "__main__":
    unittest.main()
