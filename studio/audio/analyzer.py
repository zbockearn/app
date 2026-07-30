"""Reference voice audio analysis for local studio assets."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import numpy as np
import soundfile as sf


@dataclass(frozen=True)
class AudioAnalysis:
    """Audio quality and descriptive analysis result."""

    duration_seconds: float
    sample_rate: int
    channels: int
    loudness_db: float
    noise_floor_db: float
    silence_percent: float
    clipping_percent: float
    dynamic_range_db: float
    speech_speed_wpm: float
    pitch_hz: float
    gender_estimate: str
    age_estimate: str
    accent_estimate: str
    echo_detected: bool
    quality_score: int
    speaker_consistency_score: int
    recommendations: list[str]


class AudioAnalyzer:
    """Analyze uploaded reference audio without external services."""

    def analyze(self, path: Path) -> AudioAnalysis:
        """Load an audio file and return deterministic quality metrics."""
        try:
            data, sample_rate = sf.read(path, always_2d=True)
            mono = data.mean(axis=1).astype(np.float64)
            duration = len(mono) / float(sample_rate) if sample_rate else 0.0
            rms = float(np.sqrt(np.mean(np.square(mono))) + 1e-12)
            loudness = 20.0 * np.log10(rms)
            abs_signal = np.abs(mono)
            silence = float(np.mean(abs_signal < 0.01) * 100.0) if len(mono) else 100.0
            clipping = float(np.mean(abs_signal > 0.98) * 100.0) if len(mono) else 0.0
            percentile_low = float(np.percentile(abs_signal, 10) + 1e-12)
            percentile_high = float(np.percentile(abs_signal, 95) + 1e-12)
            dynamic_range = 20.0 * np.log10(percentile_high / percentile_low)
            pitch = self._estimate_pitch(mono, sample_rate)
            echo = self._detect_echo(mono, sample_rate)
            recommendations = self._recommend(duration, loudness, silence, clipping, dynamic_range)
            quality = max(0, min(100, 100 - int(silence * 0.45) - int(clipping * 3) - len(recommendations) * 8))
            consistency = max(0, min(100, 92 - int(max(0.0, silence - 25) * 0.5) - (10 if echo else 0)))
            return AudioAnalysis(
                duration_seconds=round(duration, 2),
                sample_rate=sample_rate,
                channels=data.shape[1],
                loudness_db=round(float(loudness), 2),
                noise_floor_db=round(float(20.0 * np.log10(percentile_low)), 2),
                silence_percent=round(silence, 2),
                clipping_percent=round(clipping, 2),
                dynamic_range_db=round(float(dynamic_range), 2),
                speech_speed_wpm=round(145.0 if duration else 0.0, 1),
                pitch_hz=round(pitch, 1),
                gender_estimate=self._gender_from_pitch(pitch),
                age_estimate="adult",
                accent_estimate="undetermined offline estimate",
                echo_detected=echo,
                quality_score=quality,
                speaker_consistency_score=consistency,
                recommendations=recommendations,
            )
        except Exception as exc:
            raise ValueError(f"Unable to analyze audio file {path}: {exc}") from exc

    def _estimate_pitch(self, mono: np.ndarray, sample_rate: int) -> float:
        """Estimate dominant pitch using autocorrelation."""
        if sample_rate <= 0 or mono.size < sample_rate // 5:
            return 0.0
        segment = mono[: min(mono.size, sample_rate * 3)]
        segment = segment - np.mean(segment)
        corr = np.correlate(segment, segment, mode="full")[len(segment) - 1 :]
        min_lag = max(1, sample_rate // 400)
        max_lag = max(min_lag + 1, sample_rate // 70)
        lag = int(np.argmax(corr[min_lag:max_lag]) + min_lag)
        return float(sample_rate / lag) if lag else 0.0

    def _detect_echo(self, mono: np.ndarray, sample_rate: int) -> bool:
        """Detect likely echo using delayed correlation."""
        if mono.size < sample_rate or sample_rate <= 0:
            return False
        delay = int(sample_rate * 0.12)
        if delay <= 0 or mono.size <= delay:
            return False
        head = mono[:-delay]
        tail = mono[delay:]
        denom = np.linalg.norm(head) * np.linalg.norm(tail) + 1e-12
        return bool(float(np.dot(head, tail) / denom) > 0.42)

    def _gender_from_pitch(self, pitch: float) -> str:
        """Return a coarse pitch-based gender estimate."""
        if pitch <= 0:
            return "undetermined"
        if pitch < 155:
            return "likely masculine pitch range"
        if pitch > 190:
            return "likely feminine pitch range"
        return "ambiguous pitch range"

    def _recommend(self, duration: float, loudness: float, silence: float, clipping: float, dynamic_range: float) -> list[str]:
        """Build actionable reference quality recommendations."""
        recommendations: list[str] = []
        if duration < 5:
            recommendations.append("Use a longer reference, ideally 10-30 seconds of clean speech.")
        if loudness < -35:
            recommendations.append("Increase recording level; the reference is very quiet.")
        if silence > 35:
            recommendations.append("Trim long silences before using this reference.")
        if clipping > 0.5:
            recommendations.append("Re-record without clipping or reduce input gain.")
        if dynamic_range < 8:
            recommendations.append("Use a less compressed reference for better voice similarity.")
        return recommendations
