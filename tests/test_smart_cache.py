"""Cache tests for smart cache integrity handling."""
from pathlib import Path
from studio.cache.smart_cache import SmartCache


def test_smart_cache_reuses_valid_file(tmp_path: Path) -> None:
    """Smart cache should store and retrieve valid files."""
    source = tmp_path / "audio.wav"
    source.write_bytes(b"audio")
    cache = SmartCache(tmp_path / "cache")
    entry = cache.put_file(source, "generated")
    assert cache.get(entry.key) is not None


def test_smart_cache_invalidates_corruption(tmp_path: Path) -> None:
    """Smart cache should invalidate corrupted cached files."""
    source = tmp_path / "audio.wav"
    source.write_bytes(b"audio")
    cache = SmartCache(tmp_path / "cache")
    entry = cache.put_file(source, "generated")
    Path(entry.path).write_bytes(b"corrupt")
    assert cache.get(entry.key) is None
