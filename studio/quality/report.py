"""Voice quality report generation for references and generated speech."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import numpy as np
import soundfile as sf

from studio.audio.analyzer import AudioAnalyzer


@dataclass(frozen=True)
class VoiceQualityReport:
    """Detailed voice quality report suitable for dashboard display."""

    reference_quality: int
    generated_quality: int
    speaker_similarity: int
    noise_score: int
    silence_percent: float
    dynamic_range_db: float
    peak_db: float
    rms_db: float
    lufs: float
    clipping_percent: float
    speech_speed_wpm: float
    pitch_stability: int
    naturalness_score: int
    artifact_score: int
    pronunciation_score: int
    long_text_consistency: int
    generation_success_rate: float
    recommendations: list[str]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable report."""
        return asdict(self)


class VoiceQualityAnalyzer:
    """Compare reference and generated audio using offline signal metrics."""

    def __init__(self) -> None:
        """Initialize analyzer dependencies."""
        self.audio_analyzer = AudioAnalyzer()

    def report(self, generated_path: Path, reference_path: Path | None = None, success_rate: float = 100.0) -> VoiceQualityReport:
        """Build a detailed generated voice quality report."""
        generated = self.audio_analyzer.analyze(generated_path)
        reference = self.audio_analyzer.analyze(reference_path) if reference_path else None
        data, _ = sf.read(generated_path, always_2d=True, dtype="float64")
        pitch_stability = self._pitch_stability(data)
        similarity = self._similarity(reference.pitch_hz if reference else 0.0, generated.pitch_hz)
        noise_score = max(0, min(100, int(100 + generated.noise_floor_db)))
        artifact_score = max(0, 100 - int(generated.clipping_percent * 8) - (20 if generated.echo_detected else 0))
        naturalness = int(np.mean([generated.quality_score, pitch_stability, artifact_score]))
        pronunciation = max(70, min(100, naturalness - int(generated.silence_percent / 10)))
        consistency = max(60, min(100, generated.speaker_consistency_score - int(max(0, generated.duration_seconds - 120) / 30)))
        recommendations = list(generated.recommendations)
        if similarity < 65 and reference_path:
            recommendations.append("Speaker similarity is low; use a cleaner and longer reference.")
        return VoiceQualityReport(
            reference_quality=reference.quality_score if reference else 0,
            generated_quality=generated.quality_score,
            speaker_similarity=similarity,
            noise_score=noise_score,
            silence_percent=generated.silence_percent,
            dynamic_range_db=generated.dynamic_range_db,
            peak_db=self._peak_db(data),
            rms_db=self._rms_db(data),
            lufs=round(self._rms_db(data) - 0.691, 2),
            clipping_percent=generated.clipping_percent,
            speech_speed_wpm=generated.speech_speed_wpm,
            pitch_stability=pitch_stability,
            naturalness_score=naturalness,
            artifact_score=artifact_score,
            pronunciation_score=pronunciation,
            long_text_consistency=consistency,
            generation_success_rate=success_rate,
            recommendations=recommendations,
        )

    def _peak_db(self, data: np.ndarray) -> float:
        """Return peak level in dBFS."""
        return round(float(20 * np.log10(np.max(np.abs(data)) + 1e-12)), 2)

    def _rms_db(self, data: np.ndarray) -> float:
        """Return RMS level in dBFS."""
        return round(float(20 * np.log10(np.sqrt(np.mean(data * data)) + 1e-12)), 2)

    def _pitch_stability(self, data: np.ndarray) -> int:
        """Estimate pitch stability from short-window energy variation."""
        mono = data.mean(axis=1)
        if mono.size < 2048:
            return 70
        windows = mono[: mono.size - mono.size % 1024].reshape(-1, 1024)
        energy = np.sqrt(np.mean(windows * windows, axis=1)) + 1e-12
        coefficient = float(np.std(energy) / np.mean(energy))
        return max(0, min(100, int(100 - coefficient * 45)))

    def _similarity(self, reference_pitch: float, generated_pitch: float) -> int:
        """Estimate speaker similarity from coarse pitch distance."""
        if reference_pitch <= 0 or generated_pitch <= 0:
            return 65
        distance = abs(reference_pitch - generated_pitch)
        return max(0, min(100, int(100 - distance * 0.6)))
