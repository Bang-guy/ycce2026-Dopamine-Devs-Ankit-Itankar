"""Synthetic PC 2 evaluation; intentionally does not claim real-world validation."""

from __future__ import annotations

import json
import time
import tracemalloc
from pathlib import Path

import numpy as np

import life_detection
import noice_reduction
import tdoa_localization


def false_positive_evaluation(rate: float = 1000.0) -> dict:
    time_axis = np.arange(4096) / rate
    rng = np.random.default_rng(2026)
    cases = {
        "generator": (
            0.8 * np.sin(2 * np.pi * 50 * time_axis)
            + 0.25 * np.sin(2 * np.pi * 100 * time_axis)
        ),
        "floodwater": rng.normal(size=time_axis.size),
        "environmental": (
            0.3 * np.sin(2 * np.pi * 3 * time_axis)
            + 0.02 * rng.normal(size=time_axis.size)
        ),
    }
    results = {}
    for name, signal in cases.items():
        processed = noice_reduction.process_signals(
            signal, rate, bandpass_hz=None
        )
        screening = life_detection.screen_potential_life(
            signal, rate, processed=processed
        ).to_dict()
        results[name] = {
            "status": screening["detection_status"],
            "confirmed_life": screening["confirmed_life"],
            "rejection_reason": screening["rejection_reason"],
        }
    false_confirmations = sum(
        value["confirmed_life"] for value in results.values()
    )
    return {
        "cases": results,
        "false_confirmations": false_confirmations,
        "synthetic_only": True,
    }


def localization_evaluation() -> dict:
    rate = 48000.0
    speed = 1800.0
    sensors = np.array([
        [0.0, 0.0, 0.0],
        [2.0, 0.0, 0.0],
        [0.0, 2.0, 0.0],
        [0.5, 0.5, 1.5],
    ])
    truth = np.array([1.0, 1.0, -2.0])
    rng = np.random.default_rng(101)
    source = rng.normal(size=8192)

    def shift_channel(channel, shift):
        if shift >= 0:
            return np.concatenate((np.zeros(shift), channel))[:channel.size]
        shift = -shift
        return np.concatenate((channel[shift:], np.zeros(shift)))

    distances = np.linalg.norm(sensors - truth, axis=1)
    reference_time = distances[0] / speed
    shifts = [
        int(round((distance / speed - reference_time) * rate))
        for distance in distances
    ]
    channels = np.column_stack([shift_channel(source, shift) for shift in shifts])
    result = tdoa_localization.localize_tdoa(
        channels,
        sensors,
        rate,
        speed,
        synchronization={"status": "synchronized", "maximum_drift_samples": 0.0},
    )
    if result.status == "VALID" and result.coordinates_m is not None:
        estimate = np.array([
            result.coordinates_m["x"],
            result.coordinates_m["y"],
            result.coordinates_m["z"],
        ])
        error = float(np.linalg.norm(estimate - truth))
    else:
        estimate = None
        error = None
    return {
        "status": result.status,
        "euclidean_error_m": error,
        "estimate_m": None if estimate is None else estimate.tolist(),
        "ground_truth_m": truth.tolist(),
        "controlled_synthetic_case": True,
    }


def performance_evaluation() -> dict:
    rate = 1000.0
    rng = np.random.default_rng(42)
    signal = rng.normal(size=(4096, 2))
    tracemalloc.start()
    started = time.perf_counter()
    noice_reduction.process_signals(signal, rate, bandpass_hz=None)
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "elapsed_seconds": elapsed,
        "tracemalloc_peak_bytes": peak,
        "samples": signal.shape[0],
        "channels": signal.shape[1],
    }


def main() -> None:
    report = {
        "false_positive_evaluation": false_positive_evaluation(),
        "localization_evaluation": localization_evaluation(),
        "performance_evaluation": performance_evaluation(),
        "warning": (
            "Synthetic measurements only. No real-world human-detection or "
            "disaster-site accuracy claim."
        ),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
