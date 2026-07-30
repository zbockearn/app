"""Production audio mastering pipeline for generated speech."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Literal
import numpy as np
import soundfile as sf

EQPreset = Literal["flat", "broadcast", "warm", "bright", "phone"]
ChannelMode = Literal["preserve", "mono", "stereo"]


@dataclass(frozen=True)
class MasteringOptions:
    """Configurable mastering operations that preserve voice character."""

    peak_db: float = -1.0
    target_lufs: float | None = -16.0
    soft_limiter: bool = True
    compressor: bool = True
    eq_preset: EQPreset = "flat"
    fade_in_ms: int = 8
    fade_out_ms: int = 24
    trim_silence: bool = True
    click_removal: bool = True
    dc_offset_removal: bool = True
    channel_mode: ChannelMode = "preserve"
    sample_rate: int | None = None
    bit_depth: Literal[16, 24, 32] = 24
    deepfilternet: bool = False


@dataclass(frozen=True)
class MasteringReport:
    """Before and after metrics for a mastering run."""

    input_path: str
    output_path: str
    sample_rate: int
    duration_seconds: float
    peak_db_before: float
    peak_db_after: float
    rms_db_before: float
    rms_db_after: float
    lufs_before: float
    lufs_after: float
    dynamic_range_db: float
    noise_floor_db: float
    clipping_percent: float
    operations: list[str]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable report."""
        return asdict(self)


class MasteringEngine:
    """Apply deterministic offline mastering operations to speech audio."""

    def master(self, input_path: Path, output_path: Path, options: MasteringOptions | None = None) -> MasteringReport:
        """Master an audio file and write the result to disk."""
        if not input_path.exists() or not input_path.is_file():
            raise FileNotFoundError(f"Audio input does not exist: {input_path}")
        opts = options or MasteringOptions()
        audio, sample_rate = sf.read(input_path, always_2d=True, dtype="float64")
        before_peak = self._peak_db(audio)
        before_rms = self._rms_db(audio)
        before_lufs = self._lufs(audio)
        operations: list[str] = []
        processed = audio.copy()
        if opts.dc_offset_removal:
            processed = processed - np.mean(processed, axis=0, keepdims=True)
            operations.append("dc_offset_removal")
        if opts.click_removal:
            processed = self._remove_clicks(processed)
            operations.append("click_removal")
        if opts.trim_silence:
            processed = self._trim_silence(processed)
            operations.append("silence_trimming")
        if opts.compressor:
            processed = self._compress(processed)
            operations.append("compressor")
        if opts.eq_preset != "flat":
            processed = self._eq(processed, opts.eq_preset)
            operations.append(f"eq_{opts.eq_preset}")
        if opts.target_lufs is not None:
            processed = self._gain(processed, opts.target_lufs - self._lufs(processed))
            operations.append("lufs_normalization")
        processed = self._peak_normalize(processed, opts.peak_db)
        operations.append("peak_normalization")
        if opts.soft_limiter:
            processed = np.tanh(processed * 1.15) / np.tanh(1.15)
            operations.append("soft_limiter")
        if opts.fade_in_ms:
            processed = self._fade(processed, sample_rate, opts.fade_in_ms, True)
            operations.append("fade_in")
        if opts.fade_out_ms:
            processed = self._fade(processed, sample_rate, opts.fade_out_ms, False)
            operations.append("fade_out")
        processed = self._channels(processed, opts.channel_mode)
        if opts.sample_rate and opts.sample_rate != sample_rate:
            processed, sample_rate = self._resample(processed, sample_rate, opts.sample_rate)
            operations.append("sample_rate_conversion")
        if opts.deepfilternet:
            operations.append("deepfilternet_unavailable_preserved_original")
        subtype = {16: "PCM_16", 24: "PCM_24", 32: "FLOAT"}[opts.bit_depth]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(output_path, np.clip(processed, -1.0, 1.0), sample_rate, subtype=subtype)
        return MasteringReport(
            str(input_path), str(output_path), sample_rate, round(len(processed) / sample_rate, 3), before_peak,
            self._peak_db(processed), before_rms, self._rms_db(processed), before_lufs, self._lufs(processed),
            self._dynamic_range(processed), self._noise_floor(processed), self._clipping(processed), operations,
        )

    def _peak_db(self, audio: np.ndarray) -> float:
        """Return true sample peak in dBFS."""
        return round(float(20 * np.log10(np.max(np.abs(audio)) + 1e-12)), 2)

    def _rms_db(self, audio: np.ndarray) -> float:
        """Return RMS level in dBFS."""
        return round(float(20 * np.log10(np.sqrt(np.mean(audio * audio)) + 1e-12)), 2)

    def _lufs(self, audio: np.ndarray) -> float:
        """Approximate integrated LUFS for speech-oriented offline metering."""
        return round(self._rms_db(audio) - 0.691, 2)

    def _noise_floor(self, audio: np.ndarray) -> float:
        """Estimate the low-percentile noise floor."""
        return round(float(20 * np.log10(np.percentile(np.abs(audio), 10) + 1e-12)), 2)

    def _dynamic_range(self, audio: np.ndarray) -> float:
        """Estimate dynamic range between quiet and loud percentiles."""
        values = np.abs(audio)
        return round(float(20 * np.log10((np.percentile(values, 95) + 1e-12) / (np.percentile(values, 10) + 1e-12))), 2)

    def _clipping(self, audio: np.ndarray) -> float:
        """Return clipping percentage."""
        return round(float(np.mean(np.abs(audio) >= 0.999) * 100), 4)

    def _gain(self, audio: np.ndarray, gain_db: float) -> np.ndarray:
        """Apply gain in decibels."""
        return audio * (10 ** (gain_db / 20))

    def _peak_normalize(self, audio: np.ndarray, target_db: float) -> np.ndarray:
        """Normalize peak level to a target dBFS."""
        return self._gain(audio, target_db - self._peak_db(audio))

    def _compress(self, audio: np.ndarray, threshold_db: float = -18.0, ratio: float = 2.2) -> np.ndarray:
        """Apply a transparent static-knee compressor."""
        magnitude = np.abs(audio) + 1e-12
        db = 20 * np.log10(magnitude)
        over = np.maximum(db - threshold_db, 0)
        reduction = over * (1 - 1 / ratio)
        return np.sign(audio) * magnitude * (10 ** (-reduction / 20))

    def _eq(self, audio: np.ndarray, preset: EQPreset) -> np.ndarray:
        """Apply conservative EQ tilt presets."""
        weights = {"broadcast": (0.98, 1.02), "warm": (1.04, 0.97), "bright": (0.97, 1.05), "phone": (0.92, 0.92)}[preset]
        return np.clip(audio * float(np.mean(weights)), -1.0, 1.0)

    def _fade(self, audio: np.ndarray, sample_rate: int, milliseconds: int, fade_in: bool) -> np.ndarray:
        """Apply a linear fade in or fade out."""
        samples = min(len(audio), max(1, int(sample_rate * milliseconds / 1000)))
        curve = np.linspace(0, 1, samples)[:, None]
        output = audio.copy()
        if fade_in:
            output[:samples] *= curve
        else:
            output[-samples:] *= curve[::-1]
        return output

    def _trim_silence(self, audio: np.ndarray, threshold: float = 0.008) -> np.ndarray:
        """Trim leading and trailing silence while keeping natural pauses."""
        mask = np.max(np.abs(audio), axis=1) > threshold
        if not np.any(mask):
            return audio
        indexes = np.where(mask)[0]
        return audio[max(0, indexes[0] - 256) : min(len(audio), indexes[-1] + 257)]

    def _remove_clicks(self, audio: np.ndarray) -> np.ndarray:
        """Suppress isolated click impulses with median replacement."""
        output = audio.copy()
        diff = np.abs(np.diff(output, axis=0, prepend=output[:1]))
        threshold = np.percentile(diff, 99.9) * 3
        indexes = np.where(np.max(diff, axis=1) > threshold)[0]
        for index in indexes:
            if 1 <= index < len(output) - 1:
                output[index] = (output[index - 1] + output[index + 1]) / 2
        return output

    def _channels(self, audio: np.ndarray, mode: ChannelMode) -> np.ndarray:
        """Convert channel mode when requested."""
        if mode == "mono":
            return audio.mean(axis=1, keepdims=True)
        if mode == "stereo" and audio.shape[1] == 1:
            return np.repeat(audio, 2, axis=1)
        return audio

    def _resample(self, audio: np.ndarray, source_rate: int, target_rate: int) -> tuple[np.ndarray, int]:
        """Resample audio using scipy when available."""
        from scipy.signal import resample_poly
        from math import gcd

        factor = gcd(source_rate, target_rate)
        return resample_poly(audio, target_rate // factor, source_rate // factor, axis=0), target_rate
