"""Signal ingestion for the SUB-SURFACE PC 2 life-detection engine.

This module intentionally stops at validated, normalized recording data.  Filtering,
event detection, GCC-PHAT, localization, and classification belong to later PC 2 stages.
"""

from __future__ import annotations

import csv
import struct
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np


class IngestionError(ValueError):
    """Base class for clear, caller-safe ingestion failures."""


class UnsupportedFormatError(IngestionError):
    pass


class InvalidRecordingError(IngestionError):
    pass


@dataclass(frozen=True)
class IngestedSignal:
    data: np.ndarray
    sampling_rate_hz: float
    source_format: str
    source_path: str | None = None

    @property
    def channel_count(self) -> int:
        return int(self.data.shape[1])

    @property
    def sample_count(self) -> int:
        return int(self.data.shape[0])

    @property
    def duration_seconds(self) -> float:
        return self.sample_count / self.sampling_rate_hz


def _positive_rate(value: object, name: str = "sampling_rate_hz") -> float:
    try:
        rate = float(value)
    except (TypeError, ValueError) as exc:
        raise InvalidRecordingError(f"{name} must be a positive number.") from exc
    if not np.isfinite(rate) or rate <= 0:
        raise InvalidRecordingError(f"{name} must be a finite number greater than zero.")
    return rate


def _normalize_array(
    signal: object,
    sampling_rate_hz: object,
    expected_channels: int | None = None,
    layout: str = "samples_channels",
) -> tuple[np.ndarray, float]:
    if layout not in ("samples_channels", "channels_samples"):
        raise InvalidRecordingError(
            "layout must be 'samples_channels' or 'channels_samples'."
        )

    try:
        array = np.asarray(signal)
    except (TypeError, ValueError) as exc:
        raise InvalidRecordingError("Signal cannot be converted to a NumPy array.") from exc

    if array.size == 0:
        raise InvalidRecordingError("Signal cannot be empty.")
    if array.dtype.kind not in "iuf":
        raise InvalidRecordingError("Signal values must be numeric.")

    try:
        array = array.astype(np.float64, copy=False)
    except (TypeError, ValueError, OverflowError) as exc:
        raise InvalidRecordingError("Signal values must be numeric.") from exc

    if array.ndim == 1:
        array = array[:, np.newaxis]
    elif array.ndim == 2:
        if layout == "channels_samples":
            array = array.T
    else:
        raise InvalidRecordingError(
            "Signal must be a 1D array or a 2D (samples, channels) array."
        )

    if array.shape[0] == 0 or array.shape[1] == 0:
        raise InvalidRecordingError("Signal must contain samples and channels.")
    if not np.all(np.isfinite(array)):
        raise InvalidRecordingError("Signal contains NaN or Infinity values.")

    channels = int(array.shape[1])
    if expected_channels is not None:
        if isinstance(expected_channels, bool):
            raise InvalidRecordingError("expected_channels must be a positive integer.")
        try:
            numeric_channels = float(expected_channels)
        except (TypeError, ValueError) as exc:
            raise InvalidRecordingError(
                "expected_channels must be a positive integer."
            ) from exc
        if not np.isfinite(numeric_channels) or not numeric_channels.is_integer():
            raise InvalidRecordingError("expected_channels must be a positive integer.")
        expected_channels = int(numeric_channels)
        if expected_channels <= 0:
            raise InvalidRecordingError("expected_channels must be a positive integer.")
        if channels != expected_channels:
            raise InvalidRecordingError(
                f"Channel count mismatch: found {channels}, expected {expected_channels}."
            )

    return np.array(array, dtype=np.float64, copy=True), _positive_rate(sampling_rate_hz)


def validate_signal(
    signal: object,
    sampling_rate_hz: object,
    expected_channels: int | None = None,
    layout: str = "samples_channels",
) -> np.ndarray:
    """Validate an in-memory numeric signal and return it as (samples, channels)."""
    array, _ = _normalize_array(
        signal, sampling_rate_hz, expected_channels=expected_channels, layout=layout
    )
    return array


def _read_csv(path: Path) -> tuple[np.ndarray, bool, list[str] | None]:
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.reader(handle))
    except (OSError, UnicodeError) as exc:
        raise InvalidRecordingError(f"Cannot read CSV '{path}': {exc}") from exc

    if not rows:
        raise InvalidRecordingError(f"CSV '{path}' is empty.")

    def numeric_row(row: list[str]) -> bool:
        return bool(row) and all(_is_numeric(value) for value in row)

    first = rows[0]
    has_header = not numeric_row(first)
    data_rows = rows[1:] if has_header else rows
    headers = first if has_header else None

    if not data_rows:
        raise InvalidRecordingError(f"CSV '{path}' contains no data rows.")

    width = len(data_rows[0])
    if width == 0 or any(len(row) != width for row in data_rows):
        raise InvalidRecordingError(
            f"CSV '{path}' has inconsistent column counts or empty rows."
        )

    omit_first = False
    if headers:
        if len(headers) != width:
            raise InvalidRecordingError(
                f"CSV '{path}' header column count does not match data."
            )
        omit_first = headers[0].strip().lower() in {
            "t", "time", "timestamp", "seconds", "sec"
        }
        if omit_first:
            width -= 1

    if width <= 0:
        raise InvalidRecordingError(f"CSV '{path}' contains no signal columns.")

    values: list[list[float]] = []
    for row_number, row in enumerate(data_rows, start=2 if has_header else 1):
        start = 1 if omit_first else 0
        try:
            values.append([float(value.strip()) for value in row[start:]])
        except (TypeError, ValueError) as exc:
            raise InvalidRecordingError(
                f"CSV '{path}' contains non-numeric data on row {row_number}."
            ) from exc

    return np.asarray(values, dtype=np.float64), has_header, (
        headers[1:] if omit_first and headers else headers
    )


def _is_numeric(value: str) -> bool:
    try:
        float(value.strip())
        return True
    except (TypeError, ValueError):
        return False


def _npz_metadata(data: np.lib.npyio.NpzFile) -> dict[str, object]:
    metadata: dict[str, object] = {}
    for key in data.files:
        lower = key.lower()
        if lower in ("sampling_rate_hz", "sample_rate_hz", "sampling_rate", "fs"):
            try:
                metadata["sampling_rate_hz"] = float(np.asarray(data[key]).reshape(-1)[0])
            except (ValueError, TypeError, IndexError):
                pass
    return metadata


def _read_npz(path: Path, array_key: str | None) -> tuple[np.ndarray, dict[str, object]]:
    try:
        with np.load(path, allow_pickle=False) as archive:
            metadata = _npz_metadata(archive)
            rate_keys = {
                "sampling_rate_hz",
                "sample_rate_hz",
                "sampling_rate",
                "fs",
            }
            array_keys = [key for key in archive.files if key.lower() not in rate_keys]
            if array_key is not None:
                if array_key not in archive.files:
                    raise InvalidRecordingError(
                        f"NumPy archive '{path}' has no array named '{array_key}'. "
                        f"Available arrays: {', '.join(archive.files)}"
                    )
                return np.asarray(archive[array_key]), metadata
            if len(array_keys) != 1:
                raise InvalidRecordingError(
                    f"NumPy archive '{path}' contains {len(array_keys)} signal arrays; "
                    "set array_key explicitly."
                )
            return np.asarray(archive[array_keys[0]]), metadata
    except InvalidRecordingError:
        raise
    except (OSError, ValueError, EOFError) as exc:
        raise InvalidRecordingError(f"Cannot read NumPy file '{path}': {exc}") from exc


def _read_wav(path: Path) -> tuple[np.ndarray, float, int]:
    try:
        with wave.open(str(path), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            rate = wav.getframerate()
            frames = wav.getnframes()
            raw = wav.readframes(frames)
    except (OSError, EOFError, wave.Error) as exc:
        raise InvalidRecordingError(f"Cannot read WAV '{path}': {exc}") from exc

    if channels <= 0:
        raise InvalidRecordingError(f"WAV '{path}' declares no channels.")
    if width not in (1, 2, 3, 4):
        raise InvalidRecordingError(
            f"WAV '{path}' uses unsupported PCM sample width {width * 8}-bit."
        )
    if rate <= 0:
        raise InvalidRecordingError(f"WAV '{path}' has an invalid sampling rate.")

    expected_bytes = channels * frames * width
    if len(raw) != expected_bytes:
        raise InvalidRecordingError(
            f"WAV '{path}' is truncated or corrupted "
            f"(expected {expected_bytes} bytes, found {len(raw)})."
        )

    if width == 1:
        samples = np.frombuffer(raw, dtype=np.uint8).astype(np.float64)
        samples = (samples - 128.0) / 128.0
    elif width == 2:
        samples = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif width == 4:
        samples = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        values = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        unsigned = (
            values[:, 0].astype(np.int64)
            | (values[:, 1].astype(np.int64) << 8)
            | (values[:, 2].astype(np.int64) << 16)
        )
        unsigned[unsigned >= 0x800000] -= 0x1000000
        samples = unsigned.astype(np.float64) / 8388608.0

    samples = samples.reshape(frames, channels)
    return samples, float(rate), channels


def ingest_signal(
    source: str | Path,
    sampling_rate_hz: object = None,
    expected_channels: int | None = None,
    layout: str = "samples_channels",
    array_key: str | None = None,
) -> IngestedSignal:
    """Load and validate CSV, NPY/NPZ, or WAV recording data.

    CSV and NumPy inputs require an external sampling rate unless it is present as
    sampling_rate_hz metadata in an NPZ archive.  CSV time columns named t, time,
    timestamp, seconds, or sec are omitted.  WAV metadata supplies its own rate.
    """
    path = Path(source)
    if not path.exists():
        raise InvalidRecordingError(f"Recording '{path}' does not exist.")
    if not path.is_file():
        raise InvalidRecordingError(f"Recording '{path}' is not a file.")

    suffix = path.suffix.lower()
    source_format = suffix.lstrip(".")

    if suffix == ".csv":
        array, _, _ = _read_csv(path)
        if sampling_rate_hz is None:
            raise InvalidRecordingError(
                "sampling_rate_hz is required for CSV recordings."
            )
    elif suffix == ".npy":
        try:
            array = np.load(path, allow_pickle=False)
        except (OSError, ValueError, EOFError) as exc:
            raise InvalidRecordingError(f"Cannot read NumPy file '{path}': {exc}") from exc
        if sampling_rate_hz is None:
            raise InvalidRecordingError(
                "sampling_rate_hz is required for NPY recordings."
            )
    elif suffix == ".npz":
        array, metadata = _read_npz(path, array_key)
        if sampling_rate_hz is None:
            sampling_rate_hz = metadata.get("sampling_rate_hz")
        if sampling_rate_hz is None:
            raise InvalidRecordingError(
                "sampling_rate_hz is required for NPZ recordings when archive metadata "
                "does not contain one."
            )
    elif suffix in (".wav", ".wave"):
        array, sampling_rate_hz, wav_channels = _read_wav(path)
        source_format = "wav"
        if expected_channels is not None and wav_channels != expected_channels:
            raise InvalidRecordingError(
                f"Channel count mismatch: found {wav_channels}, expected "
                f"{expected_channels}."
            )
    elif suffix == "":
        raise UnsupportedFormatError(
            f"Recording '{path}' has no file extension. Supported: CSV, NPY, NPZ, WAV."
        )
    else:
        raise UnsupportedFormatError(
            f"Unsupported recording format '{suffix}'. Supported: .csv, .npy, .npz, .wav."
        )

    normalized, rate = _normalize_array(
        array, sampling_rate_hz, expected_channels=expected_channels, layout=layout
    )
    return IngestedSignal(
        data=normalized,
        sampling_rate_hz=rate,
        source_format=source_format,
        source_path=str(path),
    )


def load_signal(*args: object, **kwargs: object) -> IngestedSignal:
    """Backward-compatible descriptive alias for ingest_signal."""
    return ingest_signal(*args, **kwargs)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Validate a PC 2 signal recording.")
    parser.add_argument("recording")
    parser.add_argument("--sampling-rate", type=float)
    parser.add_argument("--channels", type=int)
    parser.add_argument(
        "--layout", choices=("samples_channels", "channels_samples"),
        default="samples_channels",
    )
    parser.add_argument("--array-key")
    args = parser.parse_args()

    try:
        result = ingest_signal(
            args.recording,
            sampling_rate_hz=args.sampling_rate,
            expected_channels=args.channels,
            layout=args.layout,
            array_key=args.array_key,
        )
    except IngestionError as exc:
        parser.error(str(exc))

    print(
        f"Signal accepted: {result.sample_count} samples, "
        f"{result.channel_count} channels, {result.sampling_rate_hz:g} Hz"
    )
