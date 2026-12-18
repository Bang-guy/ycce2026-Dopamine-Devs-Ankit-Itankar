"""Conservative potential-life signal screening for SUB-SURFACE PC 2.

This module consumes Module 1 data and Module 2 processing output.  It provides
feature extraction and decoy rejection only.  It does not perform classification
unless a separately supplied, labelled/calibrated model is available, and it does
not provide localization or confirm human presence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

import noice_reduction


class DetectionError(ValueError):
    pass


@dataclass
class DetectionResult:
    status: str
    signal_quality: dict[str, Any]
    features: dict[str, Any]
    classification: dict[str, Any]
    confidence: float | None
    rejection_reason: str | None
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "detection_status": self.status,
            "signal_quality": self.signal_quality,
            "features": self.features,
            "classification": self.classification,
            "confidence": self.confidence,
            "rejection_reason": self.rejection_reason,
            "processing_warnings": list(self.warnings),
            "confirmed_life": False,
            "localization_performed": False,
        }


def _channel_features(channel: np.ndarray, sampling_rate_hz: float) -> dict[str, float]:
    count = channel.size
    mean = float(np.mean(channel))
    variance = float(np.var(channel))
    std = float(np.std(channel))
    rms = float(np.sqrt(np.mean(np.square(channel))))
    peak = float(np.max(np.abs(channel)))
    zero_crossings = float(np.mean(np.diff(np.signbit(channel)).astype(float)))
    centered = channel - mean
    kurtosis = (
        float(np.mean(centered ** 4) / (variance ** 2) - 3.0)
        if variance > np.finfo(float).eps
        else 0.0
    )
    skewness = (
        float(np.mean(centered ** 3) / (std ** 3))
        if std > np.finfo(float).eps
        else 0.0
    )

    window = np.hanning(count)
    spectrum = np.fft.rfft(channel * window)
    frequencies = np.fft.rfftfreq(count, d=1.0 / sampling_rate_hz)
    magnitude = np.abs(spectrum)
    power = magnitude ** 2
    total_power = float(np.sum(power))
    if total_power <= np.finfo(float).eps:
        dominant_frequency_hz = 0.0
        dominant_ratio = 0.0
        spectral_flatness = 0.0
        centroid_hz = 0.0
    else:
        dominant_frequency_hz = float(frequencies[int(np.argmax(power))])
        dominant_ratio = float(np.max(power) / total_power)
        positive = power[power > 0]
        spectral_flatness = float(
            np.exp(np.mean(np.log(positive))) / np.mean(positive)
        ) if positive.size else 0.0
        centroid_hz = float(np.sum(frequencies * power) / total_power)

    crest = peak / rms if rms > np.finfo(float).eps else 0.0
    return {
        "mean": mean,
        "variance": variance,
        "rms": rms,
        "peak": peak,
        "crest_factor": crest,
        "zero_crossing_rate": zero_crossings,
        "excess_kurtosis": kurtosis,
        "skewness": skewness,
        "dominant_frequency_hz": dominant_frequency_hz,
        "dominant_power_ratio": dominant_ratio,
        "spectral_flatness": spectral_flatness,
        "spectral_centroid_hz": centroid_hz,
    }


def extract_features(
    processed: noice_reduction.ProcessingResult,
) -> dict[str, Any]:
    """Extract concise time, frequency, and statistical features per channel."""
    array = processed.denoised
    if array.ndim != 2:
        raise DetectionError("Processed data must have shape (samples, channels).")
    channels = [
        _channel_features(array[:, index], processed.sampling_rate_hz)
        for index in range(array.shape[1])
    ]
    return {
        "per_channel": channels,
        "channel_count": array.shape[1],
        "sample_count": array.shape[0],
        "sampling_rate_hz": processed.sampling_rate_hz,
    }


def _significant_spectral_peaks(
    channel: np.ndarray,
    sampling_rate_hz: float,
    relative_db: float = 12.0,
) -> list[float]:
    count = channel.size
    power = np.abs(np.fft.rfft(channel * np.hanning(count))) ** 2
    frequencies = np.fft.rfftfreq(count, d=1.0 / sampling_rate_hz)
    if power.size < 3 or np.max(power) <= np.finfo(float).eps:
        return []
    local = (power[1:-1] > power[:-2]) & (power[1:-1] > power[2:])
    peak_indices = np.flatnonzero(local) + 1
    if peak_indices.size == 0:
        peak_indices = np.array([int(np.argmax(power))])
    threshold = np.max(power) / (10 ** (relative_db / 10))
    return frequencies[peak_indices[power[peak_indices] >= threshold]].tolist()


def reject_decoys(
    processed: noice_reduction.ProcessingResult,
    features: dict[str, Any],
) -> tuple[bool, str | None]:
    """Apply conservative environmental/mechanical rejection rules."""
    quality = processed.quality
    if quality.get("duration_seconds", 0) < 0.1:
        return False, None
    if quality.get("warnings"):
        for warning in quality["warnings"]:
            if "zero samples" in warning.lower():
                return True, "POOR_SIGNAL_QUALITY_ZERO_SAMPLES"

    generator_channels = 0
    flood_channels = 0
    environmental_channels = 0
    for index, channel_features in enumerate(features["per_channel"]):
        channel = processed.denoised[:, index]
        flatness = channel_features["spectral_flatness"]
        peaks = _significant_spectral_peaks(channel, processed.sampling_rate_hz)
        dominant_ratio = channel_features["dominant_power_ratio"]
        centroid = channel_features["spectral_centroid_hz"]
        kurtosis = channel_features["excess_kurtosis"]

        if len(peaks) <= 2 and dominant_ratio > 0.08 and flatness < 0.35:
            generator_channels += 1
        if flatness > 0.55 and abs(kurtosis) < 1.5:
            flood_channels += 1
        if (
            (centroid < 10.0 or channel_features["dominant_frequency_hz"] < 10.0)
            and dominant_ratio > 0.08
        ):
            environmental_channels += 1

    channel_count = features["channel_count"]
    if environmental_channels >= max(1, channel_count // 2):
        return True, "ENVIRONMENTAL_DISTURBANCE_REJECTED"
    if flood_channels >= max(1, channel_count // 2):
        return True, "FLOODWATER_OR_BROADBAND_RANDOM_NOISE_REJECTED"
    if generator_channels >= max(1, channel_count // 2):
        return True, "MECHANICAL_TONAL_DECOY_REJECTED"
    return False, None


def screen_potential_life(
    samples: object,
    sampling_rate_hz: object,
    processed: noice_reduction.ProcessingResult | None = None,
) -> DetectionResult:
    """Return a conservative AMBER/UNKNOWN candidate result.

    No human-life confirmation is possible in this module.  If no independently
    labelled and calibrated classifier is supplied, classification is unsupported.
    """
    try:
        rate = float(sampling_rate_hz)
    except (TypeError, ValueError) as exc:
        raise DetectionError("sampling_rate_hz must be numeric.") from exc
    if not np.isfinite(rate) or rate <= 0:
        raise DetectionError("sampling_rate_hz must be finite and greater than zero.")

    if processed is None:
        processed = noice_reduction.process_signals(
            samples,
            rate,
            bandpass_hz=None,
            spectral_noise=False,
        )

    features = extract_features(processed)
    rejected, reason = reject_decoys(processed, features)
    warnings = list(processed.quality.get("warnings", []))
    warnings.append(
        "Potential-life output is a conservative screening result only; "
        "it does not confirm human presence."
    )

    if rejected:
        status = "REJECTED"
    elif processed.quality.get("duration_seconds", 0) < 0.5:
        status = "UNKNOWN"
        reason = reason or "INSUFFICIENT_EVIDENCE"
    else:
        status = "AMBER"
        reason = "INSUFFICIENT_LABELLED_EVIDENCE"

    return DetectionResult(
        status=status,
        signal_quality=processed.quality,
        features=features,
        classification={
            "supported": False,
            "method": "rules_only",
            "reason": (
                "No sufficiently labelled, validated and calibrated project model "
                "is available."
            ),
        },
        confidence=None,
        rejection_reason=reason,
        warnings=warnings,
    )
