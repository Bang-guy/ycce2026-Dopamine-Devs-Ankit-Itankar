# PC 2 Module Status Report

## Scope and method

This report is based on the current source files under `life ditection/`, the
specified PC 1 contract/architecture documents, and direct runs of the existing
test files. No existing Python file was modified and no packages were installed
for this audit.

The repository was not audited for real-world validity merely from passing tests.
Where a result depends on synthetic fixtures, that is stated explicitly.

Status labels:

- **IMPLEMENTED AND TESTED**: source implementation exists and direct existing
  tests exercised the behavior.
- **IMPLEMENTED BUT NOT FULLY TESTED**: substantial implementation exists, but
  the existing tests do not cover important branches or integration behavior.
- **PARTIALLY IMPLEMENTED**: only part of the requested/architectural feature
  exists.
- **NOT IMPLEMENTED**: absent or only a placeholder/proposed component exists.

## Executive findings

1. Modules 1-4 have source implementations and Module 5 has a FastAPI adapter.
2. Module 1-5 direct test files all passed in the audit run:
   - `test_life_ingestion.py`: 6 passed;
   - `test_signal_processing.py`: 7 passed;
   - `test_life_detection.py`: 6 passed;
   - `test_tdoa_localization.py`: 5 passed;
   - `test_service.py`: 3 passed.
3. The complete source-level pipeline is connected in `service.py`: ingestion
   (for `recording_ref`), processing, conservative screening, and TDOA.
   `channels` requests bypass Module 1 because they are already supplied arrays.
4. The modules are not all fully connected to PC 1: no PC 1 remote gateway code
   was found that forwards `/api/detection/analyze` to PC 2 `/analyze`, and no
   multipart PC 1 upload transport is implemented.
5. `confirmed_life` is always false because `DetectionResult.to_dict()` hard-codes
   `"confirmed_life": False` and `screen_potential_life()` is explicitly a
   rule-only screening function without a validated human-life classifier.
6. `confidence` is always null because `screen_potential_life()` sets
   `confidence=None`, and `service.py` emits its top-level `confidence: None`.
   This is intentional in the current source: no calibrated model exists.
7. Service-level `detected` is always false because `service.py` hard-codes
   `"detected": False`; it neither maps an AMBER/REJECTED/UNKNOWN status nor
   another supported criterion to detection.
8. No real project datasets or real sensor recordings were found in the audited
   PC 2 source/test area. Tests and evaluation scripts use synthetic arrays.

## Module status table

| Feature/component | Status | Basis |
|---|---|---|
| CSV/NPY/NPZ/WAV ingestion | IMPLEMENTED AND TESTED | Load/validation implementation and ingestion tests |
| Channel/rate/value validation | IMPLEMENTED AND TESTED | Current ingestion tests cover normal/invalid cases |
| Channel-wise normalization | IMPLEMENTED AND TESTED | Processing tests cover normalization |
| SciPy/FFT band-pass processing | IMPLEMENTED AND TESTED | Processing tests exercise the fallback/current environment; SciPy branch availability may depend on environment |
| Spectral noise reduction | IMPLEMENTED BUT NOT FULLY TESTED | Implemented, some processing tests enable/use it; no robust external-noise/noise-estimate coverage |
| PyWavelets denoising | PARTIALLY IMPLEMENTED | Code exists behind optional import; tests mainly cover unavailable behavior; no substantive enabled PyWavelets denoising fixture result was asserted in the existing test suite |
| FFT and spectrogram output | IMPLEMENTED AND TESTED | Processing tests assert FFT/spectrogram shape and results |
| Time-domain features/quality | IMPLEMENTED AND TESTED | Processing tests assert features/quality paths |
| Rule-only decoy feature extraction | IMPLEMENTED AND TESTED | Detection tests exercise multi-channel features and decoys |
| Generator/flood/environment decoy rejection | IMPLEMENTED AND TESTED | Synthetic detection tests and evaluation cover these cases |
| Human-life classification | NOT IMPLEMENTED | Explicitly unsupported; no model or labelled data |
| Calibrated confidence | NOT IMPLEMENTED | Confidence is deliberately null |
| GCC-PHAT | IMPLEMENTED AND TESTED | TDOA unit tests cover positive/negative synthetic delays |
| TDOA estimation and 3D solve | IMPLEMENTED AND TESTED | Synthetic known-source and blind script cases exist |
| Synchronization/rate/geometry validation | IMPLEMENTED AND TESTED | Tests cover mismatch, assumed sync, coplanar geometry |
| Localization uncertainty | PARTIALLY IMPLEMENTED | Approximate Jacobian/residual covariance code exists; not calibrated/fully tested |
| FastAPI `/health` | IMPLEMENTED AND TESTED | Service test checks health |
| FastAPI `/analyze` JSON channels | IMPLEMENTED AND TESTED | Service tests cover mismatch and synthetic decoy |
| Server-local `recording_ref` | IMPLEMENTED BUT NOT FULLY TESTED | Service code loads files through Module 1; no service test for successful file ingestion |
| PC 1 remote gateway forwarding | NOT IMPLEMENTED | No PC 1 service was found forwarding `/api/detection/analyze` to PC 2 |
| Multipart PC 1→PC 2 upload | NOT IMPLEMENTED | Contract is proposed/not finalized; PC 2 service has JSON plus server-local path |
| False-positive synthetic evaluation | IMPLEMENTED AND TESTED | Evaluation script and detection tests generate and report synthetic cases |
| Blind synthetic localization evaluation | IMPLEMENTED AND TESTED | Script produces synthetic cases/errors, but not real-world evidence |
| Processing latency/memory evaluation | PARTIALLY IMPLEMENTED | Script uses wall clock/tracemalloc; no repeat/statistical run harness or 8 GB Windows benchmark |
| Real dataset/field evaluation | NOT IMPLEMENTED | No real datasets/recordings found |

## Module 1: `life_ingestion.py`

### Implemented

- CSV, NPY, NPZ, and PCM WAV loading.
- shape normalization to `(samples, channels)` or channels-first conversion.
- positive finite sampling-rate validation.
- finite numeric-value checks.
- channel-count and empty/invalid file checks.
- WAV header/channel/rate/frame consistency checks.

### Tests

`test_life_ingestion.py`: 6 direct tests passed. Temporary synthetic CSV, NPY,
NPZ, WAV, layout, invalid, and mismatch cases are present.

### Gaps

- `recording_ref`/remote upload resolution is not a general PC 1 transport.
- CSV schema assumptions are specific (recognized time column names).
- No real project recordings/datasets are included.
- No successful noninteractive WAV/NPZ service integration test was found.

## Module 2: `noice_reduction.py`

### Implemented

- independent channel normalization;
- SciPy SOS Butterworth band-pass with NumPy FFT fallback;
- conservative FFT spectral gating;
- optional PyWavelets soft-threshold denoising;
- FFT, spectrogram-style magnitude output, time features, and quality metadata.

### Tests

`test_signal_processing.py`: 7 direct tests passed.

### Gaps/limitations

- The tests do not establish real sensor frequency behavior or optimal defaults.
- Spectral-noise and PyWavelets branches are not fully represented by enabled,
  substantive success assertions.
- The module's spectrogram is NumPy magnitude output, not a plotting/reporting
  pipeline.
- SciPy/PyWavelets behavior is environment-dependent.

## Module 3: `life_detection.py`

### Implemented

- per-channel time/statistical/frequency features;
- rule-based generator tonal/mechanical, floodwater broadband, and environmental
  rejection;
- `REJECTED`, `UNKNOWN`, and `AMBER` statuses;
- structured feature/quality/classification/rejection/warning output.

### Tests

`test_life_detection.py`: 6 direct tests passed. Cases include synthetic generator,
floodwater, environmental, mixed/ambiguous, short, and multi-channel features.

### Why `confirmed_life` is always false

`DetectionResult.to_dict()` hard-codes `"confirmed_life": False`. The module
explicitly says there is no labelled/calibrated model and is designed only as
screening, so no code path sets a confirmed-life result.

### Why `confidence` is always null

`screen_potential_life()` constructs `DetectionResult(confidence=None)`, and
no calibrated classifier or confidence mapping exists.

## Module 4: `tdoa_localization.py`

### Implemented

- GCC-PHAT cross-correlation and sub-sample interpolation;
- relative TDOA delays;
- sensor count/rate/sync/geometry checks;
- Gauss-Newton range-difference solve;
- residual, Jacobian rank, GDOP and approximate covariance/uncertainty fields.

### Tests

`test_tdoa_localization.py`: 5 direct tests passed. Direct GCC-PHAT shifts,
controlled known-source solve, unsynchronized metadata, coplanar geometry, and
sampling mismatch are covered.

### Gaps

- Constant homogeneous direct-path propagation is assumed.
- The uncertainty is approximate and not calibrated.
- Sensor latency/cable/clock modeling is absent.
- Real rubble/reflection/heterogeneous-medium validation is absent.

## Module 5: `service.py`

### Implemented and tested

- `/health`.
- `/analyze` for JSON `channels`.
- channel/sensor-count and coordinate checks.
- processing/detection/localization orchestration.
- structured top-level PC 1-style response.

The direct `test_service.py` run: 3 passed.

### Why service-level `detected` is always false

`service.py` returns `"detected": False` unconditionally. It does not derive
the field from Module 3 `detection_status`, localization, or a supported
human-life criterion.

### `recording_ref`

If `channels` is absent, `_load_channels()` checks whether `recording_ref` is a
file visible to the PC 2 process and sends it through `life_ingestion`. It is
not PC 1 multipart/upload transport or a remote artifact resolver. No successful
`recording_ref` service test was found.

## Complete pipeline connection

For JSON `channels`, the pipeline is:

`/analyze` → processing Module 2 → detection Module 3 → TDOA Module 4 →
structured response.

Module 1 is not used for JSON `channels`, because those arrays are already
provided. For `recording_ref`, `_load_channels()` invokes Module 1.

The pipeline is therefore source-connected, but not fully PC 1 integrated:

- no PC 1 route/gateway forwarding implementation was found;
- no multipart upload contract implementation was found;
- PC 1 and PC 2 `/analyze` request shapes differ because PC 2 extends
  `channels`, `synchronization`, and `bandpass_hz`;
- synchronization metadata is absent from the proposed PC 1 contract;
- PC 2's health version is `0.2.0`, while the proposed PC 1 contract example is
  `0.1.0`; this is a documentation/version mismatch, not inherently incompatible.

## PC 1 contract and architecture findings

The proposed contract:

- requests `recording_ref`, `sampling_rate_hz`,
  `propagation_velocity_mps`, `sensors`, ground truth, and synthetic data;
- proposes `/health` and `/analyze`;
- permits PC 2 to prefer multipart and asks for developer sign-off;
- response fields include coordinates, confidence, signal type, decoy/rejection,
  uncertainty, and processing metadata.

PC 1 architecture describes:

- PC 1 sends LAN HTTP `POST /analyze`;
- explicit engine timeout;
- no fabricated fallback;
- AMBER/UNAVAILABLE rather than GREEN/SAFE for missing data.

The repository has PC 1 health probing configuration, but no `pc2_gateway`
implementation was found in the searched backend. This may be incomplete or
outside the files/specified current repository state.

## Evaluation scripts

### `evaluate_pc2.py`

- contains synthetic decoy, controlled TDOA, and processing performance
  sections;
- reports the synthetic decoys as rejected and `confirmed_life=false`;
- does not establish real human detection or field localization;
- performance uses one wall-clock/tracemalloc run, not a statistical Windows 8 GB
  benchmark.

### `blind_evaluate_pc2.py`

- creates synthetic source shifts and hides truth from the solver in function
  flow;
- calculates Euclidean error against truth afterward;
- is controlled-algorithm evidence only.

No real blind dataset or real disaster sensor data is present.

## Missing for PC1 integration

1. Confirmed PC 1-to-PC 2 gateway/route implementation.
2. A finalized shared `/analyze` request/response contract.
3. File transport agreement: server-local `recording_ref`, multipart upload, or
   artifact reference.
4. Synchronization metadata in the official shared contract.
5. Mapping of PC 2 `UNKNOWN/AMBER/REJECTED` into PC 1 fields and no fabricated
   `detected=true` or `confidence`.
6. Handling for unavailable PC 2 results without fake fallback.
7. PC 2 response validation in PC 1 for coordinates/confidence/null fields.
8. Version and endpoint confirmation.
9. Live LAN test and timeout/error propagation test.

## Components needing improvement

1. Replace or supplement hard-coded detection fields after a validated model/
   calibrated criterion exists.
2. Implement an explicit human-life candidate policy if and only if labelled
   validation supports it.
3. Make top-level `detected` derive from a documented, supported criterion rather
   than remain permanently false.
4. Add official PC 1 gateway, transport, and contract tests.
5. Calibrate localization uncertainty and improve synchronization/clock/sensor
   delay and heterogeneous propagation modeling.
6. Add real or licensed labelled datasets and prevent data leakage in future
   training/evaluation.
7. Expand noise/wavelet branch tests and real-file service tests.
8. Replace single-run performance measurement with repeated and environment-
   documented benchmarks.
9. Add error responses and integration tests for unavailable/invalid remote PC 2.

## Overall conclusion

The PC 2 repository has substantial source-level implementations for ingestion,
processing, conservative decoy screening, GCC-PHAT/TDOA, synthetic evaluation,
and a lightweight FastAPI adapter. Direct existing tests passed, but important
architectural pieces remain incomplete: no validated human-life classifier,
calibrated confidence, real datasets/validation, finalized PC 1 gateway/file
transport integration, or field-realistic localization confidence.
