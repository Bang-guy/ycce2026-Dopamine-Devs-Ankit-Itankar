"""GCC-PHAT TDOA and conservative multi-sensor localization for PC 2.

This module uses supplied sensor coordinates and propagation assumptions only.
It is not evidence of reliable source localization unless synchronization and
geometry quality checks pass.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import numpy as np


class LocalizationError(ValueError):
    pass


@dataclass
class LocalizationResult:
    status: str
    coordinates_m: dict[str, float] | None
    uncertainty_m: dict[str, float] | None
    uncertainty_radius_m: float | None
    delay_seconds: list[float]
    residual_m: float
    quality: dict[str, object]
    warnings: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "localization_status": self.status,
            "coordinates_m": self.coordinates_m,
            "uncertainty_m": self.uncertainty_m,
            "uncertainty_radius_m": self.uncertainty_radius_m,
            "tdoa_seconds": self.delay_seconds,
            "residual_m": self.residual_m,
            "quality": self.quality,
            "warnings": list(self.warnings),
            "assumptions": list(self.assumptions),
            "synthetic_accuracy_not_real_world": True,
        }


def gcc_phat(
    reference: object,
    other: object,
    sampling_rate_hz: object,
    max_delay_seconds: float | None = None,
) -> tuple[float, float]:
    """Estimate (other arrival - reference arrival) using GCC-PHAT.

    Positive delay means the other channel is delayed relative to the reference.
    """
    ref = np.asarray(reference, dtype=np.float64).reshape(-1)
    oth = np.asarray(other, dtype=np.float64).reshape(-1)
    rate = float(sampling_rate_hz)
    if ref.size != oth.size or ref.size < 2:
        raise LocalizationError("GCC-PHAT channels must have equal length and at least 2 samples.")
    if not np.isfinite(rate) or rate <= 0:
        raise LocalizationError("sampling_rate_hz must be finite and greater than zero.")
    if not np.all(np.isfinite(ref)) or not np.all(np.isfinite(oth)):
        raise LocalizationError("GCC-PHAT channel values must be finite.")

    n = ref.size
    fft_size = 1
    while fft_size < 2 * n - 1:
        fft_size <<= 1
    reference_fft = np.fft.rfft(ref - np.mean(ref), n=fft_size)
    other_fft = np.fft.rfft(oth - np.mean(oth), n=fft_size)
    cross_spectrum = np.conj(reference_fft) * other_fft
    magnitude = np.abs(cross_spectrum)
    cross_spectrum[magnitude > np.finfo(float).eps] /= magnitude[magnitude > np.finfo(float).eps]
    correlation = np.fft.irfft(cross_spectrum, n=fft_size)
    correlation = np.concatenate((correlation[-(n - 1):], correlation[:n]))

    center = n - 1
    lag_values = np.arange(-(n - 1), n)
    if max_delay_seconds is not None:
        limit = int(np.floor(float(max_delay_seconds) * rate))
        allowed = np.abs(lag_values) <= limit
        scores = np.where(allowed, correlation, -np.inf)
    else:
        scores = correlation

    peak = int(np.argmax(scores))
    lag = int(lag_values[peak])

    # Parabolic sub-sample interpolation.
    if 0 < peak < scores.size - 1 and np.all(np.isfinite(scores[peak - 1:peak + 2])):
        left, middle, right = scores[peak - 1:peak + 2]
        denominator = left - 2 * middle + right
        offset = 0.0 if abs(denominator) <= np.finfo(float).eps else 0.5 * (left - right) / denominator
        offset = float(np.clip(offset, -0.5, 0.5))
    else:
        offset = 0.0
    delay = (lag + offset) / rate
    peak_value = float(scores[peak])
    return delay, peak_value


def validate_sensor_geometry(sensor_coordinates: object) -> np.ndarray:
    sensors = np.asarray(sensor_coordinates, dtype=np.float64)
    if sensors.ndim != 2 or sensors.shape[1] != 3:
        raise LocalizationError("Sensor coordinates must be shape (N, 3) in metres.")
    if sensors.shape[0] < 4:
        raise LocalizationError("At least 4 sensors are required for 3D TDOA localization.")
    if not np.all(np.isfinite(sensors)):
        raise LocalizationError("Sensor coordinates contain NaN or Infinity.")

    centered = sensors - sensors[0]
    rank = int(np.linalg.matrix_rank(centered))
    if rank < 3:
        raise LocalizationError(
            "Sensor geometry is deficient: coordinates do not span 3 dimensions."
        )

    if np.any(np.linalg.norm(sensors[:, None, :] - sensors[None, :, :], axis=2)[np.triu_indices(sensors.shape[0], 1)] < 1e-6):
        raise LocalizationError("Sensor coordinates contain duplicate/near-duplicate positions.")
    singular_values = np.linalg.svd(centered, compute_uv=False)
    if singular_values[-1] <= 1e-8 * singular_values[0]:
        raise LocalizationError("Sensor geometry is ill-conditioned for 3D localization.")
    return sensors


def validate_synchronization(
    channels: object,
    sampling_rates_hz: Iterable[object],
    synchronization: dict[str, object] | None = None,
) -> dict[str, object]:
    data = np.asarray(channels, dtype=np.float64)
    if data.ndim == 1:
        data = data[:, np.newaxis]
    if data.ndim != 2:
        raise LocalizationError("Channels must have shape (samples, channels).")
    rates = [float(value) for value in sampling_rates_hz]
    if not rates or any(not np.isfinite(rate) or rate <= 0 for rate in rates):
        raise LocalizationError("All channel sampling rates must be positive and finite.")
    if max(rates) - min(rates) > 1e-9:
        raise LocalizationError("Channel sampling rates are incompatible.")
    if data.shape[1] != len(rates):
        raise LocalizationError("Channel count does not match sampling-rate metadata.")
    if data.shape[0] < 8:
        raise LocalizationError("Recording is too short for reliable TDOA analysis.")

    sync = synchronization or {}
    status = str(sync.get("status", "assumed")).lower()
    if status not in ("synchronized", "assumed"):
        return {
            "valid": False,
            "status": status,
            "reason": "Synchronization status is neither synchronized nor explicitly assumed.",
        }
    max_drift = sync.get("maximum_drift_samples")
    try:
        drift = float(max_drift) if max_drift is not None else None
    except (TypeError, ValueError):
        return {"valid": False, "status": status, "reason": "Invalid maximum_drift_samples."}
    if drift is not None and (not np.isfinite(drift) or drift < 0):
        return {"valid": False, "status": status, "reason": "Invalid maximum_drift_samples."}
    if status == "assumed" or (drift is not None and drift > 1.0):
        return {
            "valid": False,
            "status": status,
            "reason": "Precise coordinate estimation requires synchronized clocks; "
                      "shared clock/synchronization has not been verified.",
        }
    return {"valid": True, "status": status, "maximum_drift_samples": drift}


def estimate_tdoas_gcc(
    channels: object,
    sampling_rate_hz: object,
    reference_index: int = 0,
    max_delay_seconds: float | None = None,
) -> list[float]:
    data = np.asarray(channels, dtype=np.float64)
    if data.ndim == 1:
        data = data[:, np.newaxis]
    if data.ndim != 2:
        raise LocalizationError("Channels must have shape (samples, channels).")
    if reference_index < 0 or reference_index >= data.shape[1]:
        raise LocalizationError("reference_index is outside channel range.")
    return [
        0.0 if index == reference_index else gcc_phat(
            data[:, reference_index],
            data[:, index],
            sampling_rate_hz,
            max_delay_seconds,
        )[0]
        for index in range(data.shape[1])
    ]


def _gauss_newton(
    sensors: np.ndarray,
    observed_range_diffs_m: np.ndarray,
    propagation_speed_mps: float,
    initial_position: np.ndarray,
) -> tuple[np.ndarray, float, np.ndarray]:
    position = np.asarray(initial_position, dtype=np.float64).copy()
    for _ in range(30):
        residuals = np.empty(sensors.shape[0] - 1)
        jacobian = np.empty((sensors.shape[0] - 1, 3))
        reference_distance = np.linalg.norm(position - sensors[0])
        if reference_distance <= np.finfo(float).eps:
            return position, np.inf, jacobian
        for index in range(1, sensors.shape[0]):
            sensor_distance = np.linalg.norm(position - sensors[index])
            residuals[index - 1] = (
                sensor_distance - reference_distance
                - observed_range_diffs_m[index - 1]
            )
            jacobian[index - 1] = (
                (position - sensors[index]) / sensor_distance
                - (position - sensors[0]) / reference_distance
            )
        step = np.linalg.lstsq(jacobian, -residuals, rcond=None)[0]
        position += step
        if np.linalg.norm(step) < 1e-6:
            break
    residuals = np.array([
        np.linalg.norm(position - sensors[index])
        - np.linalg.norm(position - sensors[0])
        - observed_range_diffs_m[index - 1]
        for index in range(1, sensors.shape[0])
    ])
    final_jacobian = np.empty((sensors.shape[0] - 1, 3))
    reference_distance = np.linalg.norm(position - sensors[0])
    for index in range(1, sensors.shape[0]):
        final_jacobian[index - 1] = (
            (position - sensors[index]) / np.linalg.norm(position - sensors[index])
            - (position - sensors[0]) / reference_distance
        )
    return position, float(np.sqrt(np.mean(residuals ** 2))), final_jacobian


def localize_tdoa(
    channels: object,
    sensor_coordinates: object,
    sampling_rate_hz: object,
    propagation_speed_mps: object,
    synchronization: dict[str, object] | None = None,
) -> LocalizationResult:
    data = np.asarray(channels, dtype=np.float64)
    if data.ndim == 1:
        data = data[:, np.newaxis]
    if data.ndim != 2:
        raise LocalizationError("Channels must have shape (samples, channels).")
    sensors = validate_sensor_geometry(sensor_coordinates)
    if data.shape[1] != sensors.shape[0]:
        raise LocalizationError("Channel count must equal sensor-coordinate count.")

    rate = float(sampling_rate_hz)
    if not np.isfinite(rate) or rate <= 0:
        raise LocalizationError("sampling_rate_hz must be finite and greater than zero.")
    sync = validate_synchronization(
        data, [rate] * data.shape[1], synchronization=synchronization
    )
    speed = float(propagation_speed_mps)
    if not np.isfinite(speed) or speed <= 0:
        raise LocalizationError("propagation_speed_mps must be finite and greater than zero.")

    warnings = []
    if not sync["valid"]:
        warnings.append(sync["reason"])
        return LocalizationResult(
            status="UNKNOWN",
            coordinates_m=None,
            uncertainty_m=None,
            uncertainty_radius_m=None,
            delay_seconds=[],
            residual_m=float("inf"),
            quality={"synchronization": sync, "sensor_count": sensors.shape[0]},
            warnings=warnings,
            assumptions=[
                "Direct-path constant-speed propagation",
                f"Propagation speed: {speed:g} m/s",
            ],
        )

    delays = estimate_tdoas_gcc(data, rate)
    observed_range_diffs = speed * np.asarray(delays)[1:]
    sensor_center = np.mean(sensors, axis=0)
    position, rms_residual, jacobian = _gauss_newton(
        sensors, observed_range_diffs, speed, sensor_center
    )

    sing = np.linalg.svd(jacobian, compute_uv=False)
    geometry_rank = int(np.linalg.matrix_rank(jacobian))
    gdop = float(np.sqrt(np.trace(np.linalg.pinv(jacobian.T @ jacobian))))
    if geometry_rank < 3 or not np.isfinite(rms_residual):
        warnings.append("Localization Jacobian lacks full 3D rank.")
        status = "UNKNOWN"
    elif rms_residual > max(0.25, 2.0 / rate * speed):
        warnings.append(
            "Range-difference residual is too large for a reliable source location."
        )
        status = "UNKNOWN"
    else:
        status = "VALID"

    covariance = None
    uncertainty = None
    uncertainty_radius = None
    if jacobian.shape[0] >= 3 and geometry_rank == 3:
        gram = jacobian.T @ jacobian
        pseudo = np.linalg.pinv(gram)
        delay_variance_m2 = (speed / rate) ** 2
        covariance = pseudo * max(rms_residual ** 2, delay_variance_m2)
        uncertainty = np.sqrt(np.maximum(np.diag(covariance), 0))
        uncertainty_radius = float(np.linalg.norm(uncertainty))

    if gdop > 20:
        warnings.append("Poor geometry (high GDOP); coordinate precision may be unreliable.")
    if uncertainty is not None and uncertainty_radius > 5.0:
        warnings.append("Estimated uncertainty exceeds 5 m.")

    if status == "UNKNOWN":
        coordinates = None
        uncertainty = None
        uncertainty_radius = None

    quality = {
        "sampling_rate_hz": rate,
        "sensor_count": sensors.shape[0],
        "synchronization": sync,
        "geometry_rank": geometry_rank,
        "gdop": gdop,
        "smallest_jacobian_singular_value": float(sing[-1]) if sing.size else None,
    }
    coordinates = None
    if status == "VALID":
        coordinates = {"x": float(position[0]), "y": float(position[1]), "z": float(position[2])}

    uncertainty_dict = None
    if uncertainty is not None:
        uncertainty_dict = {
            "x_m": float(uncertainty[0]),
            "y_m": float(uncertainty[1]),
            "z_m": float(uncertainty[2]),
        }
    return LocalizationResult(
        status=status,
        coordinates_m=coordinates,
        uncertainty_m=uncertainty_dict,
        uncertainty_radius_m=uncertainty_radius,
        delay_seconds=[float(value) for value in delays],
        residual_m=rms_residual,
        quality=quality,
        warnings=warnings,
        assumptions=[
            "Direct-path constant-speed propagation",
            f"Propagation speed: {speed:g} m/s",
            "Sensor clocks share a verified or explicitly accepted common time base",
        ],
    )
