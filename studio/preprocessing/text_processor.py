"""Text statistics and normalization utilities for studio workflows."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class TextMetrics:
    """Computed text authoring metrics."""

    characters: int
    words: int
    sentences: int
    paragraphs: int
    estimated_tokens: int
    estimated_duration_seconds: float
    reading_time_minutes: float


class TextProcessor:
    """Normalize scripts and compute authoring metrics."""

    _sentence_pattern = re.compile(r"[^.!?]+[.!?]?")
    _word_pattern = re.compile(r"\b[\w'-]+\b", re.UNICODE)

    def normalize(self, text: str) -> str:
        """Normalize unicode, whitespace, URLs, emails, and common symbols."""
        try:
            normalized = unicodedata.normalize("NFKC", text or "")
            normalized = re.sub(r"https?://\S+", " link ", normalized)
            normalized = re.sub(r"\b[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}\b", " email address ", normalized)
            normalized = normalized.replace("&", " and ")
            normalized = re.sub(r"[\t\r\f\v]+", " ", normalized)
            normalized = re.sub(r"[ ]{2,}", " ", normalized)
            normalized = re.sub(r"\n{3,}", "\n\n", normalized)
            return normalized.strip()
        except Exception as exc:
            raise ValueError(f"Unable to normalize text: {exc}") from exc

    def metrics(self, text: str) -> TextMetrics:
        """Compute script metrics for the editor panel."""
        clean = self.normalize(text)
        words = len(self._word_pattern.findall(clean))
        sentences = len([s for s in self._sentence_pattern.findall(clean) if s.strip()])
        paragraphs = len([p for p in clean.split("\n\n") if p.strip()]) or (1 if clean else 0)
        tokens = max(1, round(len(clean) / 4)) if clean else 0
        duration = words / 2.55 if words else 0.0
        reading = words / 220 if words else 0.0
        return TextMetrics(len(clean), words, sentences, paragraphs, tokens, round(duration, 1), round(reading, 2))

    def chunk(self, text: str, max_chars: int = 900) -> list[str]:
        """Split long text into sentence-aware chunks."""
        clean = self.normalize(text)
        chunks: list[str] = []
        current = ""
        for sentence in [s.strip() for s in self._sentence_pattern.findall(clean) if s.strip()]:
            candidate = f"{current} {sentence}".strip()
            if len(candidate) > max_chars and current:
                chunks.append(current)
                current = sentence
            else:
                current = candidate
        if current:
            chunks.append(current)
        return chunks
