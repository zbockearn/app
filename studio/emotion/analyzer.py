"""Lightweight automatic emotion analysis for multilingual scripts."""
from __future__ import annotations

import hashlib
import re
from collections import Counter

from studio.emotion.models import Emotion, EmotionAnalysis, EmotionBlend, EmotionControls, ProsodyPlan, SentenceEmotion, SpeakingStyle
from studio.preprocessing.text_processor import TextProcessor


class EmotionAnalyzer:
    """Analyze meaning, style, punctuation, dialogue, and intensity before generation."""

    _keywords: dict[Emotion, tuple[str, ...]] = {
        Emotion.HAPPY: ("happy", "glad", "smile", "khush", "خوش", "मुस्कुर", "delight"),
        Emotion.EXCITED: ("amazing", "wow", "incredible", "excited", "زبردست", "kamaal", "कमाल"),
        Emotion.SAD: ("sad", "tears", "cry", "miss", "افسوس", "dukh", "दुख"),
        Emotion.ANGRY: ("angry", "furious", "hate", "stop", "غصہ", "gussa", "गुस्सा"),
        Emotion.FEAR: ("afraid", "fear", "scared", "danger", "خوف", "dar", "डर"),
        Emotion.HOPEFUL: ("hope", "believe", "future", "امید", "umeed", "उम्मीद"),
        Emotion.URGENT: ("urgent", "now", "immediately", "quick", "فوراً", "jaldi", "जल्दी"),
        Emotion.EMERGENCY: ("emergency", "alert", "warning", "help", "bachao", "مدد", "मदद"),
        Emotion.ROMANTIC: ("love", "heart", "beloved", "محبت", "pyaar", "प्यार"),
        Emotion.MYSTERIOUS: ("mystery", "secret", "shadow", "hidden", "راز", "raaz", "रहस्य"),
        Emotion.PROFESSIONAL: ("report", "analysis", "business", "meeting", "professional"),
        Emotion.NEWS: ("breaking", "headline", "today", "announced", "news"),
        Emotion.TEACHER: ("learn", "understand", "lesson", "explain", "students"),
        Emotion.MOTIVATIONAL: ("achieve", "success", "dream", "never give up", "جیت", "jeet", "जीत"),
        Emotion.STORYTELLING: ("once", "story", "chapter", "king", "village", "kahani", "کہانی", "कहानी"),
        Emotion.FUNNY: ("funny", "joke", "haha", "lol", "مذاق", "mazaak", "मज़ाक"),
    }

    def __init__(self) -> None:
        """Initialize text normalization dependency."""
        self.text_processor = TextProcessor()

    def analyze(self, text: str, manual_emotion: Emotion | None = None, style: SpeakingStyle | None = None, controls: EmotionControls | None = None, blend: list[EmotionBlend] | None = None) -> EmotionAnalysis:
        """Return deterministic emotion metadata for text-to-speech generation."""
        normalized = self.text_processor.normalize(text)
        sentences = self.text_processor.chunk(normalized, max_chars=260) or [normalized]
        keyword_scores = self._keyword_scores(normalized)
        punctuation_scores = self._punctuation_scores(normalized)
        structure_scores = self._structure_scores(normalized)
        scores = Counter(keyword_scores) + Counter(punctuation_scores) + Counter(structure_scores)
        primary = manual_emotion or (scores.most_common(1)[0][0] if scores else Emotion.NEUTRAL)
        confidence = self._confidence(scores, primary, manual_emotion is not None)
        inferred_style = style or self._style(primary, normalized)
        final_controls = controls or self._controls(primary, normalized)
        final_blend = blend or [EmotionBlend(primary, 1.0)]
        timeline = [self._sentence_item(index, sentence, primary, scores) for index, sentence in enumerate(sentences)]
        is_dialogue = bool(re.search(r'(".*?"|“.*?”|^\s*[-–—]\s+)', normalized, re.MULTILINE))
        reason = self._reason(primary, normalized, scores)
        prompt_prefix = self._prompt_prefix(primary, inferred_style, final_controls, final_blend)
        return EmotionAnalysis(
            primary_emotion=primary,
            confidence=confidence,
            reason=reason,
            speaking_style=inferred_style,
            language_hint=self._language_hint(normalized),
            is_dialogue=is_dialogue,
            is_narration=not is_dialogue,
            intensity=self._intensity(normalized, scores),
            controls=final_controls,
            blend=final_blend,
            timeline=timeline,
            prompt_prefix=prompt_prefix,
            normalized_text=normalized,
            cache_key=hashlib.sha256(f"emotion:{normalized}:{primary.value}:{inferred_style.value}".encode()).hexdigest(),
        )

    def _keyword_scores(self, text: str) -> dict[Emotion, int]:
        """Score emotions by multilingual keyword evidence."""
        lower = text.casefold()
        scores: dict[Emotion, int] = {}
        for emotion, words in self._keywords.items():
            score = sum(2 for word in words if word.casefold() in lower)
            if score:
                scores[emotion] = score
        return scores

    def _punctuation_scores(self, text: str) -> dict[Emotion, int]:
        """Score punctuation, capitalization, questions, and exclamations."""
        scores: dict[Emotion, int] = {}
        exclamations = text.count("!")
        questions = text.count("?")
        uppercase_words = len(re.findall(r"\b[A-Z]{3,}\b", text))
        ellipses = text.count("...") + text.count("…")
        if exclamations >= 3 or uppercase_words >= 2:
            scores[Emotion.VERY_EXCITED] = 5
        elif exclamations:
            scores[Emotion.EXCITED] = 3
        if questions:
            scores[Emotion.CURIOUS] = questions * 2
        if ellipses:
            scores[Emotion.SUSPENSE] = ellipses * 2
        return scores

    def _structure_scores(self, text: str) -> dict[Emotion, int]:
        """Score dialogue, narration, transitions, commands, and paragraph style."""
        scores: dict[Emotion, int] = {}
        if re.search(r'(".*?"|“.*?”|^\s*[-–—]\s+)', text, re.MULTILINE):
            scores[Emotion.CONVERSATION] = 4
        if len(text.split("\n\n")) >= 3:
            scores[Emotion.NARRATOR] = 2
        if re.search(r"\b(first|next|finally|meanwhile|suddenly|then)\b", text, re.I):
            scores[Emotion.STORYTELLING] = 3
        if re.search(r"\b(do it|listen|remember|must|never|stop)\b", text, re.I):
            scores[Emotion.CONFIDENT] = 2
        return scores

    def _sentence_item(self, index: int, sentence: str, fallback: Emotion, global_scores: Counter[Emotion]) -> SentenceEmotion:
        """Build one emotion timeline item with prosody."""
        local_scores = Counter(self._keyword_scores(sentence)) + Counter(self._punctuation_scores(sentence))
        emotion = local_scores.most_common(1)[0][0] if local_scores else fallback
        confidence = self._confidence(local_scores or global_scores, emotion, False)
        return SentenceEmotion(index, sentence, emotion, confidence, self._reason(emotion, sentence, local_scores or global_scores), prosody=self._prosody(sentence, emotion))

    def _prosody(self, sentence: str, emotion: Emotion) -> ProsodyPlan:
        """Create smart prosody metadata for pauses, pitch, speed, and emphasis."""
        pause = 220 + min(480, len(sentence) * 2)
        if sentence.strip().endswith("?"):
            pitch = 0.08
            pause += 120
        elif emotion in {Emotion.SAD, Emotion.CALM, Emotion.SOFT, Emotion.SYMPATHETIC}:
            pitch = -0.04
            pause += 140
        elif emotion in {Emotion.EXCITED, Emotion.VERY_EXCITED, Emotion.URGENT, Emotion.EMERGENCY}:
            pitch = 0.1
            pause = max(120, pause - 90)
        else:
            pitch = 0.0
        emphasis = self._emphasis(sentence)
        markers = ["micro" if len(sentence) < 80 else "normal", "question" if sentence.endswith("?") else "sentence"]
        return ProsodyPlan(pause, pitch, self._rhythm(emotion), self._speed(emotion), self._breathiness(emotion, sentence), emphasis, markers)

    def _emphasis(self, sentence: str) -> list[str]:
        """Detect names, numbers, currencies, caps, quotes, questions, commands, and warnings."""
        terms = set(re.findall(r"\b[A-Z][a-z]{2,}\b|\b[A-Z]{3,}\b|[$₹₨€£]?\d+(?:[,.]\d+)*", sentence))
        terms.update(re.findall(r'"([^"]+)"|“([^”]+)”', sentence))
        flattened = [item if isinstance(item, str) else " ".join(part for part in item if part) for item in terms]
        if re.search(r"\b(warning|urgent|danger|alert|stop)\b", sentence, re.I):
            flattened.append("warning")
        return sorted({item.strip() for item in flattened if item and item.strip()})[:12]

    def _style(self, emotion: Emotion, text: str) -> SpeakingStyle:
        """Infer speaking style from emotion and script context."""
        if emotion in {Emotion.NEWS, Emotion.URGENT, Emotion.EMERGENCY}:
            return SpeakingStyle.NEWS_READER
        if emotion in {Emotion.STORYTELLING, Emotion.NARRATOR, Emotion.SUSPENSE, Emotion.HORROR}:
            return SpeakingStyle.STORYTELLING
        if emotion in {Emotion.TEACHER, Emotion.PROFESSIONAL}:
            return SpeakingStyle.TEACHER
        if emotion in {Emotion.MOTIVATIONAL, Emotion.INSPIRATIONAL}:
            return SpeakingStyle.MOTIVATIONAL_SPEAKER
        if "youtube" in text.casefold():
            return SpeakingStyle.YOUTUBE
        return SpeakingStyle.PODCAST

    def _controls(self, emotion: Emotion, text: str) -> EmotionControls:
        """Infer expressive control sliders from emotion and intensity."""
        intensity = self._intensity(text, Counter({emotion: 3}))
        energetic = emotion in {Emotion.EXCITED, Emotion.VERY_EXCITED, Emotion.ENERGETIC, Emotion.URGENT, Emotion.EMERGENCY}
        soft = emotion in {Emotion.CALM, Emotion.RELAXED, Emotion.SOFT, Emotion.WARM, Emotion.SYMPATHETIC}
        serious = emotion in {Emotion.SERIOUS, Emotion.PROFESSIONAL, Emotion.NEWS, Emotion.DOCUMENTARY}
        return EmotionControls(
            emotion_strength=intensity,
            energy=0.85 if energetic else 0.35 if soft else 0.55,
            warmth=0.75 if soft or emotion in {Emotion.FRIENDLY, Emotion.HOPEFUL} else 0.45,
            softness=0.8 if soft else 0.3 if energetic else 0.5,
            confidence=0.85 if serious or emotion in {Emotion.CONFIDENT, Emotion.MOTIVATIONAL} else 0.62,
            expressiveness=0.85 if energetic or emotion in {Emotion.STORYTELLING, Emotion.ROMANTIC} else 0.55,
            passion=0.8 if emotion in {Emotion.MOTIVATIONAL, Emotion.ROMANTIC, Emotion.ANGRY} else 0.4,
            seriousness=0.85 if serious else 0.45,
            calmness=0.85 if soft else 0.25 if energetic else 0.5,
            dramatic_level=0.85 if emotion in {Emotion.SUSPENSE, Emotion.HORROR, Emotion.MOVIE_TRAILER if hasattr(Emotion, 'MOVIE_TRAILER') else Emotion.SUSPENSE} else intensity * 0.55,
            natural_pause_strength=0.75 if emotion in {Emotion.STORYTELLING, Emotion.DOCUMENTARY, Emotion.SUSPENSE} else 0.5,
            breathing_amount=0.65 if len(text) > 500 else 0.35,
        )

    def _prompt_prefix(self, emotion: Emotion, style: SpeakingStyle, controls: EmotionControls, blend: list[EmotionBlend]) -> str:
        """Create prompt-engineering metadata for official backend inputs."""
        blend_text = ", ".join(f"{round(item.weight * 100)}% {item.emotion.value}" for item in blend)
        return (
            f"Speak in a {style.value} style with {emotion.value.lower()} emotion ({blend_text}). "
            f"Use natural pauses, human breathing, stable pronunciation, warmth {controls.warmth:.2f}, "
            f"energy {controls.energy:.2f}, expressiveness {controls.expressiveness:.2f}, seriousness {controls.seriousness:.2f}."
        )

    def _language_hint(self, text: str) -> str:
        """Infer English, Hindi, Urdu, Arabic, Roman Urdu/Hindi, or mixed language."""
        if re.search(r"[\u0600-\u06FF]", text):
            return "Urdu/Arabic script"
        if re.search(r"[\u0900-\u097F]", text):
            return "Hindi Devanagari"
        roman = re.search(r"\b(mera|tum|aap|hai|hain|kya|nahi|pyaar|dil|zindagi|khush|dukh)\b", text, re.I)
        english = re.search(r"\b(the|and|you|this|that|with|from)\b", text, re.I)
        if roman and english:
            return "Mixed English and Roman Urdu/Hindi"
        if roman:
            return "Roman Urdu/Hindi"
        return "English or mixed-language"

    def _confidence(self, scores: Counter[Emotion] | dict[Emotion, int], emotion: Emotion, manual: bool) -> float:
        """Compute emotion confidence score."""
        if manual:
            return 1.0
        counter = Counter(scores)
        total = sum(counter.values())
        if total <= 0:
            return 0.45
        return round(min(0.98, max(0.5, counter[emotion] / total + 0.35)), 3)

    def _intensity(self, text: str, scores: Counter[Emotion] | dict[Emotion, int]) -> float:
        """Estimate emotional intensity from scores, punctuation, and capitalization."""
        score_total = sum(Counter(scores).values())
        punctuation = min(4, text.count("!") + text.count("?"))
        caps = min(3, len(re.findall(r"\b[A-Z]{3,}\b", text)))
        return round(min(1.0, 0.35 + score_total * 0.06 + punctuation * 0.07 + caps * 0.06), 3)

    def _reason(self, emotion: Emotion, text: str, scores: Counter[Emotion] | dict[Emotion, int]) -> str:
        """Explain why the emotion was selected."""
        evidence = []
        if Counter(scores).get(emotion):
            evidence.append("keyword/context evidence")
        if "!" in text:
            evidence.append("exclamation intensity")
        if "?" in text:
            evidence.append("question tone")
        if re.search(r'(".*?"|“.*?”)', text):
            evidence.append("dialogue pattern")
        if not evidence:
            evidence.append("neutral narration baseline")
        return f"Detected {emotion.value} from " + ", ".join(evidence) + "."

    def _rhythm(self, emotion: Emotion) -> float:
        """Return rhythm multiplier."""
        return 1.12 if emotion in {Emotion.EXCITED, Emotion.VERY_EXCITED, Emotion.URGENT} else 0.92 if emotion in {Emotion.CALM, Emotion.SAD, Emotion.SOFT} else 1.0

    def _speed(self, emotion: Emotion) -> float:
        """Return speaking speed multiplier."""
        return 1.08 if emotion in {Emotion.EXCITED, Emotion.URGENT, Emotion.NEWS} else 0.9 if emotion in {Emotion.SAD, Emotion.CALM, Emotion.SUSPENSE} else 1.0

    def _breathiness(self, emotion: Emotion, sentence: str) -> float:
        """Return natural breathing amount."""
        base = 0.45 if len(sentence) > 160 else 0.25
        if emotion in {Emotion.SAD, Emotion.EMOTIONAL, Emotion.ROMANTIC, Emotion.SUSPENSE}:
            base += 0.18
        return round(min(1.0, base), 3)
