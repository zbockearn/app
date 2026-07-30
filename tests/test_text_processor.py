"""Unit tests for text preprocessing."""
from studio.preprocessing.text_processor import TextProcessor


def test_metrics_counts_script_features() -> None:
    """Text metrics should count words, sentences, and paragraphs."""
    metrics = TextProcessor().metrics("Hello world.\n\nThis is CosyVoice2 Ultra!")
    assert metrics.words == 6
    assert metrics.sentences == 2
    assert metrics.paragraphs == 2
    assert metrics.estimated_tokens > 0


def test_chunking_preserves_sentence_groups() -> None:
    """Chunking should return non-empty sentence-aware chunks."""
    chunks = TextProcessor().chunk("One sentence. Two sentence. Three sentence.", max_chars=24)
    assert chunks
    assert all(chunk.strip() for chunk in chunks)
