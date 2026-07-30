"""Tests for the Emotion Intelligence Engine."""
from pathlib import Path
from studio.emotion import EmotionEngine
from studio.emotion.models import Emotion


def test_emotion_engine_detects_excited_text(tmp_path: Path) -> None:
    """Excited punctuation and keywords should produce expressive metadata."""
    analysis = EmotionEngine(tmp_path).analyze("Wow! This is amazing and incredible!")
    assert analysis.primary_emotion in {Emotion.EXCITED, Emotion.VERY_EXCITED}
    assert analysis.confidence >= 0.5
    assert analysis.prompt_prefix
    assert analysis.timeline


def test_emotion_engine_supports_manual_override_and_cache(tmp_path: Path) -> None:
    """Manual override should take precedence and automatic analysis should cache."""
    engine = EmotionEngine(tmp_path)
    manual = engine.analyze("Please stay calm.", manual_emotion="Calm")
    automatic = engine.analyze("Please stay calm.")
    cached = engine.analyze("Please stay calm.")
    assert manual.primary_emotion == Emotion.CALM
    assert automatic.cache_key == cached.cache_key
