"""Smart cache for models, references, embeddings, generated audio, and text."""
from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

CacheKind = Literal["models", "references", "embeddings", "generated", "text"]


@dataclass(frozen=True)
class CacheEntry:
    """Cache entry metadata."""

    key: str
    kind: CacheKind
    path: str
    checksum: str
    bytes: int


class SmartCache:
    """Content-addressed cache with corruption detection."""

    def __init__(self, root: Path) -> None:
        """Create cache directories and metadata store."""
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "smart_cache_index.json"

    def put_file(self, source: Path, kind: CacheKind, key_seed: str | None = None) -> CacheEntry:
        """Store a file and return its cache entry."""
        if not source.exists() or not source.is_file():
            raise FileNotFoundError(f"Cache source is invalid: {source}")
        checksum = self._checksum(source)
        key = hashlib.sha256(f"{kind}:{key_seed or source.name}:{checksum}".encode()).hexdigest()
        destination = self.root / kind / f"{key}{source.suffix.lower()}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists() or self._checksum(destination) != checksum:
            shutil.copy2(source, destination)
        entry = CacheEntry(key, kind, str(destination), checksum, destination.stat().st_size)
        self._upsert(entry)
        return entry

    def get(self, key: str) -> CacheEntry | None:
        """Return a valid cache entry or invalidate corrupted data."""
        entries = self._load()
        entry = entries.get(key)
        if not entry:
            return None
        path = Path(entry.path)
        if not path.exists() or self._checksum(path) != entry.checksum:
            entries.pop(key, None)
            self._save(entries)
            return None
        return entry

    def put_text(self, text: str, key_seed: str = "text") -> CacheEntry:
        """Cache preprocessed text as UTF-8 content."""
        key = hashlib.sha256(f"text:{key_seed}:{text}".encode()).hexdigest()
        destination = self.root / "text" / f"{key}.txt"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")
        entry = CacheEntry(key, "text", str(destination), self._checksum(destination), destination.stat().st_size)
        self._upsert(entry)
        return entry

    def _checksum(self, path: Path) -> str:
        """Compute SHA-256 for a file."""
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _load(self) -> dict[str, CacheEntry]:
        """Load cache index."""
        if not self.index_path.exists():
            return {}
        raw = json.loads(self.index_path.read_text(encoding="utf-8"))
        return {key: CacheEntry(**value) for key, value in raw.items()}

    def _save(self, entries: dict[str, CacheEntry]) -> None:
        """Save cache index atomically."""
        temp = self.index_path.with_suffix(".tmp")
        temp.write_text(json.dumps({key: asdict(value) for key, value in entries.items()}, indent=2), encoding="utf-8")
        temp.replace(self.index_path)

    def _upsert(self, entry: CacheEntry) -> None:
        """Insert or replace a cache entry."""
        entries = self._load()
        entries[entry.key] = entry
        self._save(entries)
