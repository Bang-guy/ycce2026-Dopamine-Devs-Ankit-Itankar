"""Blind-structure synthetic localization evaluation (truth withheld from solver)."""

import json

import numpy as np

import tdoa_localization


RATE = 48000.0
SPEED = 1800.0
SENSORS = np.array([
    [0.0, 0.0, 0.0],
    [2.0, 0.0, 0.0],
    [0.0, 2.0, 0.0],
    [0.5, 0.5, 1.5],
])


def make_case(seed: int, truth: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(seed)
    source = rng.normal(size=8192)
    distances = np.linalg.norm(SENSORS - truth, axis=1)
    reference_time = distances[0] / SPEED
    shifts = [
        int(round((distance / SPEED - reference_time) * RATE))
        for distance in distances
    ]

    def shift(channel, amount):
        if amount >= 0:
            return np.concatenate((np.zeros(amount), channel))[:channel.size]
        amount = -amount
        return np.concatenate((channel[amount:], np.zeros(amount)))

    return np.column_stack([shift(source, amount) for amount in shifts])


def main() -> None:
    truths = [
        np.array([1.0, 1.0, -2.0]),
        np.array([-1.0, 0.5, -1.0]),
    ]
    records = []
    for index, truth in enumerate(truths):
        channels = make_case(100 + index, truth)
        result = tdoa_localization.localize_tdoa(
            channels,
            SENSORS,
            RATE,
            SPEED,
            synchronization={"status": "synchronized", "maximum_drift_samples": 0.0},
        )
        records.append({
            "case": index + 1,
            "status": result.status,
            "estimate_m": result.coordinates_m,
            "ground_truth_m": truth.tolist(),
            "euclidean_error_m": (
                None if result.coordinates_m is None else float(
                    np.linalg.norm(
                        np.array([
                            result.coordinates_m["x"],
                            result.coordinates_m["y"],
                            result.coordinates_m["z"],
                        ]) - truth
                    )
                )
            ),
        })
    print(json.dumps({
        "records": records,
        "controlled_synthetic_only": True,
    }, indent=2))


if __name__ == "__main__":
    main()
