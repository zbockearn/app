"""Emotion Intelligence Engine orchestration and caching."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from studio.emotion.analyzer import EmotionAnalyzer
from studio.emotion.models import Emotion, EmotionAnalysis, EmotionBlend, EmotionControls, SpeakingStyle


class EmotionEngine:
    """Analyze text, cache emotion metadata, and prepare backend prompt instructions."""

    def __init__(self, cache_root: Path) -> None:
        """Initialize analyzer and cache directory."""
        self.cache_root = cache_root / "emotion"
        self.cache_root.mkdir(parents=True, exist_ok=True)
        self.analyzer = EmotionAnalyzer()

    def analyze(self, text: str, manual_emotion: str | None = None, style: str | None = None, controls: EmotionControls | None = None, blend: list[EmotionBlend] | None = None) -> EmotionAnalysis:
        """Analyze text and reuse cached results for identical automatic requests."""
        emotion = Emotion(manual_emotion) if manual_emotion and manual_emotion != "Auto" else None
        speaking_style = SpeakingStyle(style) if style and style != "Auto" else None
        analysis = self.analyzer.analyze(text, emotion, speaking_style, controls, blend)
        cache_path = self.cache_root / f"{analysis.cache_key}.json"
        if cache_path.exists() and emotion is None and speaking_style is None and controls is None and blend is None:
            return self._from_cache(cache_path)
        self._save(cache_path, analysis)
        return analysis

    def enhance_generation_text(self, text: str, analysis: EmotionAnalysis) -> str:
        """Prefix text with emotion instructions for official backend prompt engineering."""
        return f"{analysis.prompt_prefix}\n\n{text}".strip()

    def emotion_names(self) -> list[str]:
        """Return supported emotion dropdown labels."""
        return ["Auto", *[emotion.value for emotion in Emotion]]

    def style_names(self) -> list[str]:
        """Return supported style dropdown labels."""
        return ["Auto", *[style.value for style in SpeakingStyle]]

    def _save(self, path: Path, analysis: EmotionAnalysis) -> None:
        """Save analysis JSON atomically."""
        payload = analysis.to_dict()
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        temp.replace(path)

    def _from_cache(self, path: Path) -> EmotionAnalysis:
        """Recreate an EmotionAnalysis object from a cached JSON payload."""
        data = json.loads(path.read_text(encoding="utf-8"))
        controls = EmotionControls(**data["controls"])
        blend = [EmotionBlend(Emotion(item["emotion"]), float(item["weight"])) for item in data["blend"]]
        timeline = []
        from studio.emotion.models import ProsodyPlan, SentenceEmotion

        for item in data["timeline"]:
            prosody = ProsodyPlan(**item["prosody"]) if item.get("prosody") else None
            timeline.append(SentenceEmotion(item["index"], item["text"], Emotion(item["emotion"]), item["confidence"], item["reason"], item.get("speaker", "Narrator"), prosody))
        return EmotionAnalysis(
            primary_emotion=Emotion(data["primary_emotion"]),
            confidence=float(data["confidence"]),
            reason=data["reason"],
            speaking_style=SpeakingStyle(data["speaking_style"]),
            language_hint=data["language_hint"],
            is_dialogue=bool(data["is_dialogue"]),
            is_narration=bool(data["is_narration"]),
            intensity=float(data["intensity"]),
            controls=controls,
            blend=blend,
            timeline=timeline,
            prompt_prefix=data["prompt_prefix"],
            normalized_text=data["normalized_text"],
            cache_key=data["cache_key"],
        )
