# PC 2 Signal Processing Parameters

This module processes data already loaded and validated by
`life ditection/life_ingestion.py`. It does not perform life classification,
localization, or GCC-PHAT.

## Default pipeline

1. Channel-wise z-score normalization.
2. Optional configurable Butterworth band-pass filtering.
3. Optional conservative FFT spectral-noise reduction.
4. Optional PyWavelets soft-threshold denoising.
5. FFT magnitude analysis.
6. FFT/STFT-style spectrogram generation.
7. Per-channel time-domain features and quality assessment.

The sampling rate is carried separately and preserved in `ProcessingResult`.
Channels are processed independently; sensor-specific band limits can be supplied
to avoid assuming that every sensor has identical frequency characteristics.

## Defaults

- Normalization: per-channel z-score.
- Band-pass: 15–250 Hz, order 4.
- Spectral noise reduction: disabled.
- Spectral estimate: first 10% of each channel, unless configured otherwise.
- Spectral attenuation: 0.1 times the estimated floor.
- Wavelet denoising: disabled unless explicitly requested and PyWavelets is installed.
- Spectrogram: up to 256-sample segments, 50% overlap.

These defaults are processing choices, not evidence of human activity.
Band-pass settings must remain below Nyquist and should be selected for the sensor
and deployment context.

## Channel-specific bands

Pass the same `(low_hz, high_hz)` pair to every channel:

```python
bandpass_hz=(15.0, 250.0)
```

Or provide one pair per channel:

```python
bandpass_hz=[(15.0, 250.0), (10.0, 200.0)]
```

The per-channel count must match the recording channel count.

## Dependencies and fallbacks

- NumPy is required.
- SciPy is preferred for Butterworth SOS zero-phase filtering. When absent, the
  band-pass stage uses an explicitly documented FFT-domain fallback.
- PyWavelets is optional. Wavelet denoising raises a clear error when unavailable.
- Spectrogram and FFT analysis use NumPy and do not require plotting libraries.

The current PC 2 environment should not silently report a SciPy implementation
when SciPy is unavailable. `ProcessingResult.parameters["scipy_available"]`
records the active dependency state.

## Noise reduction limitations

Spectral noise reduction assumes the configured initial recording interval is
representative of noise. It can remove or distort useful low-level signals and
must not be treated as proof of life. Inspection of raw, filtered, denoised,
frequency, and spectrogram outputs remains necessary.

## Synthetic test coverage

`test_signal_processing.py` contains synthetic environmental disturbance,
generator-like harmonic, floodwater-like broadband, and mixed-frequency signals.
It tests channel-wise normalization, channel-specific bands, FFT analysis,
spectrogram generation, quality metadata, invalid values, Nyquist limits,
and unavailable wavelet handling.

# PC 2 Potential-Life Screening

`life ditection/life_detection.py` consumes Module 2 `ProcessingResult` objects.
It extracts time, statistical, and frequency features, applies explicit
environmental/mechanical decoy rejection rules, and returns a structured
screening result.

No human-life confirmation or calibrated classifier is claimed. The module
returns `REJECTED`, `UNKNOWN`, or `AMBER` according to evidence and always sets
`confirmed_life=false`. Classification remains unsupported until sufficiently
labelled project data, leakage-safe train/validation/test splits, and calibrated
validation are available. Random Forest or another classifier must not be
introduced just to produce an unsupported confidence.
