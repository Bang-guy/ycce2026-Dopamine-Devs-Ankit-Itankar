# PC 2 Life Detection Engine Evaluation Report

**Status:** Synthetic development evaluation only. This report does not claim
human detection or real disaster-site validation.

## Dataset description

No project datasets or recorded debris, geophone, piezo, acoustic, generator,
floodwater, or real human-vibration recordings were found in the repository.
Evaluation therefore used generated NumPy signals:

- tonal generator-like harmonics;
- Gaussian floodwater/broadband-like noise;
- low-frequency environmental disturbance;
- controlled integer-sample-shift multi-sensor signals for TDOA.

The synthetic signals and sensor coordinates are test fixtures, not invented
project datasets.

## Test methodology

- unittest unit tests for ingestion, processing, detection, TDOA, and FastAPI
  integration.
- Rule-only decoy evaluation for generator, floodwater, and environmental
  cases.
- Known-source synthetic TDOA cases. The solver receives sensor coordinates and
  channels but not source truth.
- Blind-structure script calculates Euclidean error after solver output.
- Tracemalloc and wall-clock time for a 4096-sample, 2-channel processing case.

Euclidean error:
\[
E=\|\hat{x}-x_{\mathrm{true}}\|_2.
\]

## Evaluation conditions

- 48 kHz controlled TDOA sampling.
- 1800 m/s configured propagation speed.
- Four 3D sensors with verified/synchronized test metadata.
- Direct-path constant-speed synthetic propagation.
- Integer-sample source shifts.

## Detection metrics

No calibrated human-life classifier or labelled project dataset exists.
Accordingly, no precision, recall, F1, accuracy, AUC, or calibrated-confidence
values are reported.

## False-positive results

Measured by `evaluate_pc2.py`:

| Synthetic case | Result | Rejection reason | Confirmed life |
|---|---|---|---|
| Generator-like harmonics | REJECTED | MECHANICAL_TONAL_DECOY_REJECTED | false |
| Gaussian floodwater-like broadband noise | REJECTED | FLOODWATER_OR_BROADBAND_RANDOM_NOISE_REJECTED | false |
| Low-frequency environmental disturbance | REJECTED | ENVIRONMENTAL_DISTURBANCE_REJECTED | false |

Measured false confirmations: 0 synthetic decoys. This is not a 0% real-world
false-positive-rate result.

## Localization error

`evaluate_pc2.py` measured one controlled case with Euclidean error
**0.023278832224 m** and status **VALID**.

`blind_evaluate_pc2.py` measured two controlled cases:

| Case | Status | Euclidean error |
|---|---|---|
| 1 | VALID | 0.023290897621 m |
| 2 | VALID | 0.036062554389 m |

These measurements depend on exact synthetic shifts, controlled noise,
non-heterogeneous propagation, and verified synchronization. They are not
disaster-site localization accuracy.

## Processing performance

One local run of `evaluate_pc2.py` for 4096 samples and 2 channels measured:

- elapsed processing time: 0.0100096 s;
- tracemalloc peak: 379104 bytes.

Wall-clock and memory values vary by machine, Python build, dependencies,
input length, and run state. No maximum real-time or RAM guarantee is claimed.

## Service integration

The PC 2 FastAPI service implements proposed PC 1 `GET /health` and
`POST /analyze` paths. `analyze` is compatible with JSON `channels` and
`recording_ref`, but local `recording_ref` handling is intentionally limited to
a server-visible path. Multipart/upload transport and PC 1 remote forwarding
need explicit PC 1/PC 2 sign-off.

The central detection schema was made to accept `confidence: null`; PC 2 does not
invent a calibrated confidence or coordinate.

## Known limitations

- No real or labelled project dataset.
- No validated human-life classifier.
- No real-world calibration.
- No reliable proof of human presence.
- Constant-speed direct-path propagation is assumed.
- Heterogeneous debris, reflections, sensor latency/cable delay, clock drift,
  medium changes, and synchronization uncertainty can invalidate field estimates.
- Coordinate precision is not reliable unless geometry, synchronization, residual,
  and propagation assumptions pass.
- FastAPI/NumPy availability and service latency depend on environment setup.
- SciPy and PyWavelets may be unavailable.

## Unsuccessful tests

No repository-level real dataset tests could be run because no datasets or
recordings were found. Dependency setup failures were resolved for FastAPI
integration tests in the current environment; SciPy/PyWavelets may remain
optional.

## Future improvements

- Add documented, licensed, labelled datasets with group-safe splits.
- Implement and calibrate a classifier only after sufficient validation.
- Add verified clock/sensor delay metadata and uncertainty.
- Model heterogeneous propagation and sensor characteristics.
- Integrate blind real-site or controlled rubble test cases.
- Add multipart contract support after PC 1 sign-off.
- Re-run evaluation on Windows 11 8 GB hardware and report distributions,
  not single timing points.
