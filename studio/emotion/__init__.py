"""Emotion Intelligence Engine for CosyVoice2 Ultra Studio."""

from studio.emotion.engine import EmotionEngine
from studio.emotion.models import Emotion, EmotionAnalysis, EmotionBlend, EmotionControls, SpeakingStyle

__all__ = ["EmotionEngine", "Emotion", "EmotionAnalysis", "EmotionBlend", "EmotionControls", "SpeakingStyle"]
