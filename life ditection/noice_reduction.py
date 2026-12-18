"""Lightweight signal processing for the SUB-SURFACE PC 2 life-detection engine.

This module consumes already-ingested and validated (samples, channels) arrays.
It does not establish human presence and does not implement classification or localization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import numpy as np

try:
    from scipy import signal as scipy_signal
    SCIPY_AVAILABLE = True
except ImportError:
    scipy_signal = None
    SCIPY_AVAILABLE = False

try:
    import pywt
    PYWT_AVAILABLE = True
except ImportError:
    pywt = None
    PYWT_AVAILABLE = False


class ProcessingError(ValueError):
    pass


@dataclass
class ProcessingResult:
    sampling_rate_hz: float
    normalized: np.ndarray
    filtered: np.ndarray
    denoised: np.ndarray
    frequencies_hz: np.ndarray
    fft_magnitude: np.ndarray
    spectrogram_times_s: np.ndarray
    spectrogram_frequencies_hz: np.ndarray
    spectrogram: np.ndarray
    time_features: dict[str, list[float]]
    quality: dict[str, object]
    parameters: dict[str, object] = field(default_factory=dict)


def _as_channels(samples: object) -> np.ndarray:
    array = np.asarray(samples)
    if array.size == 0:
        raise ProcessingError("Signal cannot be empty.")
    if array.dtype.kind not in "iuf":
        raise ProcessingError("Signal values must be numeric.")
    array = np.asarray(array, dtype=np.float64)
    if array.ndim == 1:
        array = array[:, np.newaxis]
    if array.ndim != 2:
        raise ProcessingError("Signal must be 1D or have shape (samples, channels).")
    if array.shape[0] == 0 or array.shape[1] == 0:
        raise ProcessingError("Signal must contain samples and channels.")
    if not np.all(np.isfinite(array)):
        raise ProcessingError("Signal contains NaN or Infinity values.")
    return array


def _validate_rate(sampling_rate_hz: object) -> float:
    try:
        rate = float(sampling_rate_hz)
    except (TypeError, ValueError) as exc:
        raise ProcessingError("sampling_rate_hz must be numeric.") from exc
    if not np.isfinite(rate) or rate <= 0:
        raise ProcessingError("sampling_rate_hz must be finite and greater than zero.")
    return rate


def normalize_signals(
    samples: object,
    method: str = "zscore",
    eps: float = 1e-12,
) -> np.ndarray:
    """Normalize each channel independently without combining sensor characteristics."""
    array = _as_channels(samples)
    if eps <= 0:
        raise ProcessingError("eps must be greater than zero.")
    output = np.empty_like(array)
    for channel in range(array.shape[1]):
        column = array[:, channel]
        if method == "zscore":
            scale = np.std(column)
            center = np.mean(column)
        elif method == "robust":
            center = np.median(column)
            scale = 1.4826 * np.median(np.abs(column - center))
        elif method == "rms":
            center = 0.0
            scale = np.sqrt(np.mean(np.square(column)))
        elif method == "peak":
            center = 0.0
            scale = np.max(np.abs(column))
        else:
            raise ProcessingError(
                "Normalization method must be zscore, robust, rms, or peak."
            )
        if not np.isfinite(scale) or scale <= eps:
            output[:, channel] = column - center
        else:
            output[:, channel] = (column - center) / scale
    return output


def bandpass_filter(
    samples: object,
    sampling_rate_hz: object,
    low_hz: float,
    high_hz: float,
    order: int = 4,
) -> np.ndarray:
    """Apply the same documented passband settings to each channel independently."""
    array = _as_channels(samples)
    rate = _validate_rate(sampling_rate_hz)
    low_hz, high_hz = float(low_hz), float(high_hz)
    nyquist = rate / 2.0
    if not (0 < low_hz < high_hz < nyquist):
        raise ProcessingError(
            f"Band-pass limits must satisfy 0 < low < high < Nyquist ({nyquist:g} Hz)."
        )
    if isinstance(order, bool) or int(order) != order or int(order) < 1:
        raise ProcessingError("Filter order must be a positive integer.")
    order = int(order)

    if SCIPY_AVAILABLE:
        sos = scipy_signal.butter(order, [low_hz, high_hz], btype="bandpass",
                                  fs=rate, output="sos")
        if array.shape[0] < 3 * (2 * len(sos) + 1):
            raise ProcessingError(
                "Signal is too short for stable zero-phase SciPy band-pass filtering."
            )
        return scipy_signal.sosfiltfilt(sos, array, axis=0)

    # NumPy fallback: FFT-domain filtering is intentionally explicit and less
    # phase-distortion resistant than SOS zero-phase filtering.
    count = array.shape[0]
    if count < 8:
        raise ProcessingError("Signal is too short for band-pass filtering.")
    spectrum = np.fft.rfft(array, axis=0)
    frequencies = np.fft.rfftfreq(count, d=1.0 / rate)
    keep = (frequencies >= low_hz) & (frequencies <= high_hz)
    spectrum[~keep, :] = 0
    return np.fft.irfft(spectrum, n=count, axis=0)


def spectral_noise_reduction(
    samples: object,
    sampling_rate_hz: object,
    noise_fraction: float = 0.10,
    attenuation: float = 0.1,
    floor_fraction: float = 0.05,
) -> np.ndarray:
    """Apply conservative channel-wise FFT magnitude gating.

    noise_fraction uses the beginning of each channel as an estimate; it is not
    guaranteed to represent stationary sensor noise and should be configured per recording.
    """
    array = _as_channels(samples)
    rate = _validate_rate(sampling_rate_hz)
    if not 0 < noise_fraction < 1 or not 0 <= attenuation <= 1 or not 0 <= floor_fraction <= 1:
        raise ProcessingError("Noise-reduction fractions must be in their valid ranges.")
    if array.shape[0] < 8:
        raise ProcessingError("Signal is too short for spectral noise reduction.")

    count = array.shape[0]
    noise_count = max(1, int(count * noise_fraction))
    frequencies = np.fft.rfftfreq(count, d=1.0 / rate)
    output = np.empty_like(array)
    for channel in range(array.shape[1]):
        spectrum = np.fft.rfft(array[:, channel])
        noise_spectrum = np.fft.rfft(array[:noise_count, channel], n=count)
        noise_floor = floor_fraction * np.max(np.abs(noise_spectrum))
        estimate = np.maximum(
            np.percentile(np.abs(noise_spectrum), 50) * attenuation,
            noise_floor,
        )
        magnitude = np.abs(spectrum)
        phase = np.angle(spectrum)
        gated = np.maximum(magnitude - estimate, 0)
        gated = np.where(magnitude > estimate, gated, magnitude * attenuation)
        output[:, channel] = np.fft.irfft(gated * np.exp(1j * phase),
                                          n=count)
    return output


def wavelet_denoise(
    samples: object,
    wavelet: str = "db4",
    level: int | None = None,
) -> np.ndarray:
    """Soft-thresholding denoising; available only when PyWavelets is installed."""
    if not PYWT_AVAILABLE:
        raise ProcessingError(
            "PyWavelets is not installed; wavelet denoising is unavailable."
        )
    array = _as_channels(samples)
    if level is not None and (isinstance(level, bool) or int(level) != level or int(level) < 1):
        raise ProcessingError("Wavelet level must be a positive integer.")
    if level is not None:
        level = int(level)
    output = np.empty_like(array)
    for channel in range(array.shape[1]):
        max_level = pywt.dwt_max_level(array.shape[0], pywt.Wavelet(wavelet).dec_len)
        selected = min(level, max_level) if level is not None else max_level
        if selected < 1:
            raise ProcessingError("Signal is too short for wavelet denoising.")
        coefficients = pywt.wavedec(array[:, channel], wavelet, level=selected)
        sigma = np.median(np.abs(coefficients[-1])) / 0.67448975
        threshold = sigma * np.sqrt(2 * np.log(array.shape[0]))
        coefficients = [coefficients[0]] + [
            pywt.threshold(detail, threshold, mode="soft")
            for detail in coefficients[1:]
        ]
        output[:, channel] = pywt.waverec(coefficients, wavelet)[:array.shape[0]]
    return output


def fft_analysis(samples: object, sampling_rate_hz: object) -> tuple[np.ndarray, np.ndarray]:
    array = _as_channels(samples)
    rate = _validate_rate(sampling_rate_hz)
    if array.shape[0] < 2:
        raise ProcessingError("At least two samples are required for FFT analysis.")
    window = np.hanning(array.shape[0])[:, np.newaxis]
    spectrum = np.fft.rfft(array * window, axis=0)
    frequencies = np.fft.rfftfreq(array.shape[0], d=1.0 / rate)
    magnitude = np.abs(spectrum) / max(np.sum(window[:, 0]), 1.0)
    return frequencies, magnitude


def spectrogram(
    samples: object,
    sampling_rate_hz: object,
    segment_size: int = 256,
    overlap: float = 0.5,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    array = _as_channels(samples)
    rate = _validate_rate(sampling_rate_hz)
    if isinstance(segment_size, bool) or int(segment_size) != segment_size or int(segment_size) < 2:
        raise ProcessingError("segment_size must be an integer of at least 2.")
    segment_size = int(segment_size)
    if segment_size > array.shape[0]:
        segment_size = array.shape[0]
    if not 0 <= overlap < 1:
        raise ProcessingError("overlap must be in [0, 1).")
    hop = max(1, int(round(segment_size * (1 - overlap))))
    starts = np.arange(0, array.shape[0] - segment_size + 1, hop)
    if starts.size == 0:
        starts = np.array([0])
    frequencies = np.fft.rfftfreq(segment_size, d=1.0 / rate)
    result = np.empty((frequencies.size, starts.size, array.shape[1]))
    times = (starts + segment_size / 2) / rate
    for index, start in enumerate(starts):
        segment = array[start:start + segment_size]
        if segment.shape[0] < segment_size:
            segment = np.pad(segment, ((0, segment_size - segment.shape[0]), (0, 0)))
        window = np.hanning(segment_size)[:, np.newaxis]
        result[:, index, :] = np.abs(np.fft.rfft(segment * window, axis=0))
    return times, frequencies, result


def time_domain_features(samples: object) -> dict[str, list[float]]:
    array = _as_channels(samples)
    features: dict[str, list[float]] = {}
    mean = np.mean(array, axis=0)
    rms = np.sqrt(np.mean(np.square(array), axis=0))
    std = np.std(array, axis=0)
    peak = np.max(np.abs(array), axis=0)
    crest = np.divide(peak, rms, out=np.zeros_like(peak),
                       where=rms > np.finfo(float).eps)
    energy = np.sum(np.square(array), axis=0)
    features["mean"] = mean.tolist()
    features["rms"] = rms.tolist()
    features["std"] = std.tolist()
    features["peak"] = peak.tolist()
    features["crest_factor"] = crest.tolist()
    features["energy"] = energy.tolist()
    return features


def assess_signal_quality(samples: object, sampling_rate_hz: object) -> dict[str, object]:
    array = _as_channels(samples)
    rate = _validate_rate(sampling_rate_hz)
    duration = array.shape[0] / rate
    clipped_fraction = [
        float(np.mean(np.abs(array[:, channel]) >= 0.999 * np.max(np.abs(array[:, channel]))))
        for channel in range(array.shape[1])
    ]
    zero_fraction = [
        float(np.mean(array[:, channel] == 0)) for channel in range(array.shape[1])
    ]
    dc_offset = np.mean(array, axis=0).tolist()
    warnings = []
    if duration < 0.1:
        warnings.append("Recording is very short (<0.1 s); analyses may be unreliable.")
    if max(zero_fraction) > 0.5:
        warnings.append("One or more channels contain many zero samples.")
    if max(clipped_fraction) > 0.1:
        warnings.append("Possible clipping or repeated peak values detected.")
    return {
        "duration_seconds": duration,
        "sample_count": array.shape[0],
        "channel_count": array.shape[1],
        "dc_offset": dc_offset,
        "zero_fraction": zero_fraction,
        "peak_fraction": clipped_fraction,
        "warnings": warnings,
    }


def process_signals(
    samples: object,
    sampling_rate_hz: object,
    *,
    normalization: str = "zscore",
    bandpass_hz: Iterable[float] | Iterable[Iterable[float]] | None = (15.0, 250.0),
    filter_order: int = 4,
    spectral_noise: bool = False,
    noise_fraction: float = 0.10,
    wavelet: str | None = None,
) -> ProcessingResult:
    """Run processing stages while preserving the recording's sampling rate."""
    array = _as_channels(samples)
    rate = _validate_rate(sampling_rate_hz)
    normalized = normalize_signals(array, method=normalization)
    filtered = normalized.copy()

    bands: list[tuple[float, float] | None] = []
    if bandpass_hz is not None:
        try:
            flat = list(bandpass_hz)
        except TypeError as exc:
            raise ProcessingError("bandpass_hz must be limits or a per-channel list.") from exc
        if len(flat) == 2 and all(np.isscalar(item) for item in flat):
            bands = [(float(flat[0]), float(flat[1]))] * array.shape[1]
        else:
            if len(flat) != array.shape[1]:
                raise ProcessingError(
                    "Per-channel bandpass_hz count must match channel count."
                )
            for limits in flat:
                pair = list(limits)
                if len(pair) != 2:
                    raise ProcessingError("Each band-pass setting must contain low and high Hz.")
                bands.append((float(pair[0]), float(pair[1])))

    for channel, limits in enumerate(bands):
        if limits is not None:
            channel_filtered = bandpass_filter(
                filtered[:, channel], rate, limits[0], limits[1], filter_order
            )
            filtered[:, channel] = np.asarray(channel_filtered).reshape(-1)

    denoised = filtered
    if spectral_noise:
        denoised = spectral_noise_reduction(
            denoised, rate, noise_fraction=noise_fraction
        )
    if wavelet is not None:
        denoised = wavelet_denoise(denoised, wavelet=wavelet)

    frequencies, fft_magnitude = fft_analysis(denoised, rate)
    spectrogram_segment = max(2, min(256, denoised.shape[0]))
    times, spectrogram_frequencies, spectrogram_values = spectrogram(
        denoised, rate, segment_size=spectrogram_segment
    )
    parameters = {
        "normalization": normalization,
        "bandpass_hz": bandpass_hz,
        "filter_order": filter_order,
        "spectral_noise": spectral_noise,
        "noise_fraction": noise_fraction,
        "wavelet": wavelet,
        "scipy_available": SCIPY_AVAILABLE,
        "pywavelets_available": PYWT_AVAILABLE,
    }
    return ProcessingResult(
        sampling_rate_hz=rate,
        normalized=normalized,
        filtered=filtered,
        denoised=denoised,
        frequencies_hz=frequencies,
        fft_magnitude=fft_magnitude,
        spectrogram_times_s=times,
        spectrogram_frequencies_hz=spectrogram_frequencies,
        spectrogram=spectrogram_values,
        time_features=time_domain_features(denoised),
        quality=assess_signal_quality(denoised, rate),
        parameters=parameters,
    )
