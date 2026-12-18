# PC 2 Life Detection Engine: Output Guide

This guide describes the implementation that currently exists in `life ditection/`.
It does not claim human detection or real disaster-site validation.

## Workspace and prerequisites

Open PowerShell in the repository root:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
```

The PC 2 code uses NumPy and optional SciPy/PyWavelets/FastAPI packages. Install
the PC 2 requirements from the repository root:

```powershell
python -m pip install -r "life ditection\requirements.txt"
```

No project signal dataset or real sensor recording was found in the repository.
The checked tests and evaluation scripts use synthetic arrays/signals.

## Module 1: Signal ingestion

Files:

- `life ditection/life_ingestion.py`
- `life ditection/test_life_ingestion.py`

### What it does

The module loads and validates:

- CSV;
- NPY;
- NPZ;
- PCM WAV.

It converts the recording to a NumPy array with shape `(samples, channels)` and
preserves the supplied or WAV/NPZ sampling rate. CSV and Numpy formats require
an external `sampling_rate_hz`, unless NPZ metadata supplies it. A CSV first
column named `time`, `t`, `timestamp`, `seconds`, or `sec` is omitted.

### Input

Examples:

- CSV: numeric data, optionally with a recognized time column and channel
  headers;
- NPY: numeric 1D or 2D array;
- NPZ: numeric signal array and optional `sampling_rate_hz` metadata;
- WAV: supported PCM encoding and header rate/channel count.

There is no repository dataset used by this module. The test creates temporary
synthetic files.

### Processing

- file existence/type checks;
- CSV numeric and row-width checks;
- NumPy numeric/dimension checks;
- WAV PCM/header checks;
- finite-value checks;
- positive finite sampling-rate check;
- optional expected-channel check;
- 1D-to-one-channel and `channels_samples` conversion.

### Actual output

The command-line entry point prints a short acceptance line. For example, from
the module directory, a temporary 100-sample synthetic CSV at 100 Hz produced:

```text
Signal accepted: 100 samples, 1 channels, 100 Hz
```

The Python API returns `IngestedSignal`:

- `data`: validated array shaped `(samples, channels)`;
- `sampling_rate_hz`: selected rate;
- `source_format`: format suffix;
- `source_path`: source path;
- `channel_count`: number of columns/channels;
- `sample_count`: number of rows/samples;
- `duration_seconds`: samples divided by rate.

### Command

Create a temporary synthetic CSV, run ingestion, and remove the temporary file:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar\life ditection"
python -c "import numpy as np; t=np.arange(100)/100; np.savetxt('_audit.csv',np.column_stack((t,np.sin(2*np.pi*5*t))),delimiter=',',header='time,ch1',comments='')"
python life_ingestion.py _audit.csv --sampling-rate 100
Remove-Item _audit.csv
```

Run Module 1 tests:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
python "life ditection\test_life_ingestion.py"
```

Observed: 6 tests passed.

### Implemented/incomplete

Implemented: CSV/NPY/NPZ/WAV loading, shape/rate/value/channel validation.
Incomplete: no repository datasets, no remote/reference resolver, and no
guarantee that arbitrary CSV schemas are intended; the CSV time-column convention
is a specific implementation assumption.

## Module 2: Signal processing and noise reduction

Files:

- `life ditection/noice_reduction.py`
- `life ditection/test_signal_processing.py`

### What it does

The module performs channel-wise normalization, optional band-pass filtering,
optional conservative spectral noise reduction, optional PyWavelets denoising,
FFT analysis, spectrogram calculation, time features, and signal-quality checks.

### Input

Typically a numeric `(samples, channels)` array and:

- `sampling_rate_hz`;
- normalization method;
- optional common or per-channel `bandpass_hz`;
- filter order;
- optional spectral-noise settings;
- optional wavelet name.

The tests create synthetic environmental, generator-like, floodwater-like, and
mixed-frequency arrays.

### Processing

- normalization independently per channel;
- SciPy Butterworth SOS filtering when SciPy is available;
- FFT-domain fallback filtering if SciPy is unavailable;
- optional FFT magnitude gating;
- optional soft-threshold PyWavelets denoising;
- Hann-window FFT magnitude;
- fixed-window spectrogram-style magnitude output;
- per-channel mean/RMS/std/peak/crest/energy;
- duration, DC offset, zero fraction, peak/clipping indicators.

### Actual output

`process_signals(...)` returns `ProcessingResult` with:

- `sampling_rate_hz`;
- `normalized`: channel-wise normalized array;
- `filtered`: band-pass output;
- `denoised`: final output after optional noise/wavelet stages;
- `frequencies_hz`: FFT frequency bins;
- `fft_magnitude`: FFT magnitudes per channel;
- `spectrogram_times_s`: segment center times;
- `spectrogram_frequencies_hz`: spectrogram frequency bins;
- `spectrogram`: shape `(frequency, time, channel)` magnitudes;
- `time_features`: mean/RMS/std/peak/crest/energy lists;
- `quality`: duration, sample/channel count, DC offset, zero/peak fractions,
  and quality warnings;
- `parameters`: requested processing settings and dependency availability.

It does not print a human report automatically.

### Command

Run synthetic processing tests:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
python "life ditection\test_signal_processing.py"
```

Observed: 7 tests passed.

To inspect a small result interactively:

```powershell
cd "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar\life ditection"
python -c "import numpy as np,noice_reduction as n; r=n.process_signals(np.sin(2*np.pi*40*np.arange(4096)/1000),1000,bandpass_hz=None); print(r.sampling_rate_hz,r.normalized.shape,r.time_features,r.quality)"
```

That command returns NumPy array shapes/lists rather than an automatically
formatted report.

### Implemented/incomplete

Implemented: all Module 2 stages named in the code. Spectrogram is a NumPy
magnitude STFT-style calculation, not a saved/plotting Matplotlib spectrogram.
PyWavelets is optional and unavailable handling is explicit. Noise reduction is
not robust/stationary-noise proven and must not be interpreted as human evidence.

## Module 3: Potential-life screening

Files:

- `life ditection/life_detection.py`
- `life ditection/test_life_detection.py`

### What it does

The module extracts per-channel time/statistical/frequency features and applies
rule-based decoy rejection. It does not contain a trained model or calibrated
classifier.

### Input

- already processed `ProcessingResult`, or raw `(samples, channels)` plus rate;
- synthetic or real arrays; real labelled data is not present.

### Processing

- per-channel mean, variance, RMS, peak, crest factor, zero-crossing rate,
  kurtosis, skewness;
- dominant frequency/power ratio, spectral flatness and centroid;
- conservative tonal/mechanical, broadband/floodwater, and low-frequency
  environmental rules;
- duration/quality checks.

### Actual output

`DetectionResult.to_dict()` fields:

- `detection_status`: `REJECTED`, `UNKNOWN`, or `AMBER`;
- `signal_quality`: quality dictionary from Module 2;
- `features`: per-channel features;
- `classification`: unsupported by default;
- `confidence`: always `null`;
- `rejection_reason`;
- `processing_warnings`;
- `confirmed_life`: always `false`;
- `localization_performed`: always `false`.

Synthetic evaluation observed:

- generator-like: `REJECTED`, `MECHANICAL_TONAL_DECOY_REJECTED`;
- floodwater-like: `REJECTED`, `FLOODWATER_OR_BROADBAND_RANDOM_NOISE_REJECTED`;
- environmental: `REJECTED`, `ENVIRONMENTAL_DISTURBANCE_REJECTED`;
- confirmed-life count: 0.

No human-life classification was tested or supported.

### Commands

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
python "life ditection\test_life_detection.py"
python "life ditection\evaluate_pc2.py"
```

Observed: 6 Module 3 tests passed. Evaluation is synthetic.

### Implemented/incomplete

Implemented: features and conservative rules. Incomplete: trained/lightweight
classifier, calibrated confidence, labelled validation, and reliable human-life
classification are not implemented.

## Module 4: GCC-PHAT and TDOA localization

Files:

- `life ditection/tdoa_localization.py`;
- `life ditection/test_tdoa_localization.py`;
- `life ditection/blind_evaluate_pc2.py`.

### What it does

Uses GCC-PHAT to estimate relative channel delays and nonlinear
range-difference solving to estimate a 3D location from supplied sensor
coordinates.

### Input

- `(samples, channels)` recording;
- actual sensor coordinates;
- common sampling rate;
- propagation speed;
- synchronization metadata;
- optional expected maximum delay.

The module cannot infer actual sensor positions or prove clock synchronization.

### Processing

- FFT cross-spectrum GCC-PHAT;
- relative delay with sign convention `other - reference`;
- sub-sample parabolic delay interpolation;
- sensor geometry rank/ill-conditioning checks;
- synchronization/rate checks;
- Gauss-Newton range-difference solve;
- residual/Jacobian/GDOP/uncertainty calculations.

### Actual output

`LocalizationResult.to_dict()` fields:

- `localization_status`: `VALID` or `UNKNOWN`;
- `coordinates_m`: `{x,y,z}` or `null`;
- `uncertainty_m`: axis uncertainties or `null`;
- `uncertainty_radius_m`;
- `tdoa_seconds`: GCC-PHAT delays;
- `residual_m`;
- `quality`: rates, count, synchronization, rank, GDOP;
- `warnings`;
- `assumptions`;
- `synthetic_accuracy_not_real_world`.

Recent synthetic evaluation observed:

- controlled case: `VALID`, estimate approximately
  `(1.0, 1.0000000000000002, -2.0232788322)`, Euclidean error approximately
  `0.0232788322 m`;
- blind script: case 1 error approximately `0.0232908976 m`; case 2 approximately
  `0.0360625544 m`.

Exact timing/number output may vary slightly. These are synthetic controlled
cases only.

### Commands

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
python "life ditection\test_tdoa_localization.py"
python "life ditection\blind_evaluate_pc2.py"
```

Observed: 5 TDOA tests passed.

### Implemented/incomplete

Implemented: GCC-PHAT, geometry/synchronization/rate validation, TDOA solve,
basic residual/GDOP/approximate uncertainty. Incomplete: field propagation
model, sensor latency/cable calibration, robust synchronized timing,
uncertainty calibration, and reliable real-world validation.

## Module 5: FastAPI service and evaluation

Files:

- `life ditection/service.py`;
- `life ditection/test_service.py`;
- `life ditection/evaluate_pc2.py`;
- `life ditection/blind_evaluate_pc2.py`;
- `EVAL_REPORT.md`.

### What it does

Starts a thin FastAPI adapter for proposed PC 1 endpoints, connects Modules 1-4,
and provides synthetic evaluation scripts.

### Input

`POST /analyze` accepts JSON:

- `mission_id`;
- optional `recording_ref`;
- optional `channels` as `(samples, channels)` JSON;
- `sampling_rate_hz`;
- `propagation_velocity_mps`;
- `sensors`;
- optional ground truth;
- `synthetic_data`;
- optional synchronization metadata;
- optional band-pass settings.

Sensor coordinates are supplied metadata, not invented. The service will not
accept channel/sensor mismatches.

### Actual output

`GET /health` observed:

```json
{"status":"ok","engine":"life_detection","version":"0.2.0"}
```

`POST /analyze` includes PC 1-compatible top-level fields:

- `mission_id`, `timestamp`, `source_mode`, `synthetic_data`;
- `warnings`, `processing_status`;
- `detected`;
- `coordinates`;
- `uncertainty_radius_m`;
- `confidence`;
- `localization_error_m`;
- `signal_type`;
- `decoy_rejected`;
- `snr_db`;
- `channel_count`;
- `processing_metadata`.

In the current code `detected` is always `false`, `confidence` is `null`,
and real locations are not fabricated. Substructures include Module 3
`detection` and Module 4 `localization`.

Example short/invalid or insufficient two-sample input produced `UNKNOWN`
detection/localization, `coordinates: null`, `confidence: null`, and warnings
about short duration, zeros/clipping, and insufficient TDOA samples.

### Commands

Run unit/integration test:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
python "life ditection\test_service.py"
```

Observed: 3 service tests passed.

Start the service:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar\life ditection"
python service.py
```

The service listens on `0.0.0.0:8001`.

In another PowerShell terminal:

```powershell
curl.exe http://127.0.0.1:8001/health
```

Short insufficient-data POST example:

```powershell
$body = '{"mission_id":"AUDIT","channels":[[0,0,0,0],[0,0,0,0]],"sampling_rate_hz":1000,"propagation_velocity_mps":1800,"sensors":[{"sensor_id":"S1","x":0,"y":0,"z":0},{"sensor_id":"S2","x":2,"y":0,"z":0},{"sensor_id":"S3","x":0,"y":2,"z":0},{"sensor_id":"S4","x":0.5,"y":0.5,"z":1.5}],"synchronization":{"status":"synchronized","maximum_drift_samples":0},"synthetic_data":true}'
curl.exe -X POST "http://127.0.0.1:8001/analyze" -H "Content-Type: application/json" --data-binary "$body"
```

Run evaluations:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
python "life ditection\evaluate_pc2.py"
python "life ditection\blind_evaluate_pc2.py"
```

### Implemented/incomplete

Implemented: health/analyze adapter, JSON channel or local recording_ref input,
validation, modules 1-4 connection, structured JSON, synthetic evaluation.

Incomplete:

- multipart upload/PC 1 remote forwarding is not implemented;
- `recording_ref` is a server-local path, not PC 1 upload transport;
- `detected` is always false even for Module 3 `AMBER`;
- no calibrated classification/confidence;
- no real dataset or real-world human detection;
- no real localization validation.

## Test summary

The following current direct runs all passed:

| Test | Observed |
|---|---|
| `test_life_ingestion.py` | 6 passed |
| `test_signal_processing.py` | 7 passed |
| `test_life_detection.py` | 6 passed |
| `test_tdoa_localization.py` | 5 passed |
| `test_service.py` | 3 passed |

No test failures were observed in those direct runs.

Run all test files together:

```powershell
Set-Location "C:\Users\Sanskar\OneDrive\Desktop\dopamin devs\ycce2026-Dopamine-Devs-Ankit-Itankar"
python "life ditection\test_life_ingestion.py"
python "life ditection\test_signal_processing.py"
python "life ditection\test_life_detection.py"
python "life ditection\test_tdoa_localization.py"
python "life ditection\test_service.py"
```

## Synthetic versus real data

- Ingestion tests: synthetic temporary CSV/Numpy/WAV.
- Processing tests: synthetic NumPy signals.
- Detection tests: synthetic tonal, broadband, environmental, and mixed signals.
- TDOA tests/evaluation: synthetic shifted channels and supplied synthetic sensor
  coordinates.
- Service tests: synthetic arrays and synthetic sensor metadata.
- No real sensor recordings/datasets were found.

Therefore, any PASS or numeric localization error in this repository is
algorithm/test-fixture evidence only, not evidence of real human detection or
disaster-site localization.
