"""Typed data models for the Emotion Intelligence Engine."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Literal


class Emotion(str, Enum):
    """Supported production emotion labels."""

    NEUTRAL = "Neutral"
    HAPPY = "Happy"
    JOYFUL = "Joyful"
    EXCITED = "Excited"
    VERY_EXCITED = "Very Excited"
    ENERGETIC = "Energetic"
    SAD = "Sad"
    DEPRESSED = "Depressed"
    EMOTIONAL = "Emotional"
    CALM = "Calm"
    RELAXED = "Relaxed"
    SOFT = "Soft"
    WARM = "Warm"
    FRIENDLY = "Friendly"
    SERIOUS = "Serious"
    PROFESSIONAL = "Professional"
    DOCUMENTARY = "Documentary"
    PODCAST = "Podcast"
    TEACHER = "Teacher"
    STORYTELLING = "Storytelling"
    NARRATOR = "Narrator"
    CONVERSATION = "Conversation"
    NEWS = "News"
    MOTIVATIONAL = "Motivational"
    INSPIRATIONAL = "Inspirational"
    ADVERTISEMENT = "Advertisement"
    SUSPENSE = "Suspense"
    HORROR = "Horror"
    MYSTERIOUS = "Mysterious"
    ROMANTIC = "Romantic"
    FUNNY = "Funny"
    SARCASTIC = "Sarcastic"
    ANGRY = "Angry"
    FEAR = "Fear"
    HOPEFUL = "Hopeful"
    CONFIDENT = "Confident"
    SYMPATHETIC = "Sympathetic"
    CURIOUS = "Curious"
    SURPRISED = "Surprised"
    URGENT = "Urgent"
    EMERGENCY = "Emergency"


class SpeakingStyle(str, Enum):
    """Supported speaking style presets."""

    PODCAST = "Podcast"
    AUDIOBOOK = "Audiobook"
    TEACHER = "Teacher"
    STORYTELLING = "Storytelling"
    YOUTUBE = "YouTube"
    YOUTUBE_SHORTS = "YouTube Shorts"
    COMMERCIAL = "Commercial"
    ADVERTISEMENT = "Advertisement"
    NEWS_READER = "News Reader"
    MOTIVATIONAL_SPEAKER = "Motivational Speaker"
    SPORTS_COMMENTATOR = "Sports Commentator"
    DOCUMENTARY = "Documentary"
    CONVERSATION = "Conversation"
    INTERVIEW = "Interview"
    CUSTOMER_SUPPORT = "Customer Support"
    MEDITATION = "Meditation"
    PRAYER = "Prayer"
    CHILDREN_STORY = "Children Story"
    MOVIE_TRAILER = "Movie Trailer"
    ANIME_STYLE = "Anime Style"
    GAMING_STREAMER = "Gaming Streamer"


@dataclass(frozen=True)
class EmotionBlend:
    """A weighted emotion used for manual blending."""

    emotion: Emotion
    weight: float


@dataclass(frozen=True)
class ProsodyPlan:
    """Smart prosody controls derived from text and emotion."""

    pause_ms: int
    pitch_shift: float
    rhythm: float
    speed: float
    breathiness: float
    emphasis: list[str]
    pause_markers: list[str]


@dataclass(frozen=True)
class EmotionControls:
    """Manual intensity controls for expressive generation."""

    emotion_strength: float = 0.7
    energy: float = 0.5
    warmth: float = 0.5
    softness: float = 0.5
    confidence: float = 0.6
    expressiveness: float = 0.6
    passion: float = 0.4
    seriousness: float = 0.5
    calmness: float = 0.5
    dramatic_level: float = 0.35
    natural_pause_strength: float = 0.55
    breathing_amount: float = 0.35


@dataclass(frozen=True)
class SentenceEmotion:
    """Per-sentence emotion timeline item."""

    index: int
    text: str
    emotion: Emotion
    confidence: float
    reason: str
    speaker: Literal["Narrator", "Speaker A", "Speaker B"] = "Narrator"
    prosody: ProsodyPlan | None = None


@dataclass(frozen=True)
class EmotionAnalysis:
    """Complete emotion metadata passed to prompt engineering and UI."""

    primary_emotion: Emotion
    confidence: float
    reason: str
    speaking_style: SpeakingStyle
    language_hint: str
    is_dialogue: bool
    is_narration: bool
    intensity: float
    controls: EmotionControls
    blend: list[EmotionBlend]
    timeline: list[SentenceEmotion]
    prompt_prefix: str
    normalized_text: str
    cache_key: str

    def to_dict(self) -> dict[str, object]:
        """Return JSON-serializable analysis data."""
        data = asdict(self)
        data["primary_emotion"] = self.primary_emotion.value
        data["speaking_style"] = self.speaking_style.value
        data["blend"] = [{"emotion": item.emotion.value, "weight": item.weight} for item in self.blend]
        for item in data["timeline"]:  # type: ignore[index]
            item["emotion"] = item["emotion"].value if hasattr(item["emotion"], "value") else item["emotion"]
        return data
