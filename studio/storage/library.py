"""Local JSON-backed reference and voice library storage."""
from __future__ import annotations

import json
import shutil
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

AssetKind = Literal["reference", "voice"]


@dataclass
class VoiceAsset:
    """Metadata for a local reference or saved voice asset."""

    id: str
    name: str
    kind: AssetKind
    file_path: str
    tags: list[str] = field(default_factory=list)
    category: str = "General"
    favorite: bool = False
    recently_used: bool = False
    notes: str = ""


class LibraryStore:
    """Persist voice assets and copy imported audio into a local cache."""

    def __init__(self, root: Path) -> None:
        """Initialize store paths."""
        self.root = root
        self.assets_dir = root / "assets" / "voices"
        self.database_path = root / "cache" / "voice_library.json"
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    def list_assets(self, query: str = "", kind: AssetKind | None = None) -> list[VoiceAsset]:
        """Return assets filtered by kind and free-text query."""
        assets = self._load()
        filtered = [asset for asset in assets if kind is None or asset.kind == kind]
        if query.strip():
            needle = query.casefold()
            filtered = [asset for asset in filtered if needle in " ".join([asset.name, asset.category, *asset.tags]).casefold()]
        return filtered

    def import_file(self, source: Path, name: str | None = None, kind: AssetKind = "reference", tags: list[str] | None = None) -> VoiceAsset:
        """Import an audio file into the local library cache."""
        source = source.resolve()
        if not source.exists() or not source.is_file():
            raise FileNotFoundError(f"Audio source does not exist: {source}")
        if source.suffix.lower() not in {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac"}:
            raise ValueError(f"Unsupported audio file type: {source.suffix}")
        asset_id = uuid.uuid4().hex
        destination = self.assets_dir / f"{asset_id}{source.suffix.lower()}"
        shutil.copy2(source, destination)
        asset = VoiceAsset(asset_id, name or source.stem, kind, str(destination), tags or [])
        assets = self._load()
        assets.append(asset)
        self._save(assets)
        return asset

    def update(self, asset_id: str, **updates: Any) -> VoiceAsset:
        """Update asset metadata and persist changes."""
        assets = self._load()
        for asset in assets:
            if asset.id == asset_id:
                for key, value in updates.items():
                    if hasattr(asset, key):
                        setattr(asset, key, value)
                self._save(assets)
                return asset
        raise KeyError(f"Unknown library asset: {asset_id}")

    def delete(self, asset_id: str) -> None:
        """Delete an asset and its cached file when present."""
        assets = self._load()
        kept: list[VoiceAsset] = []
        for asset in assets:
            if asset.id == asset_id:
                path = Path(asset.file_path).resolve()
                if path.exists() and self.assets_dir.resolve() in path.parents:
                    path.unlink()
            else:
                kept.append(asset)
        self._save(kept)

    def duplicate(self, asset_id: str) -> VoiceAsset:
        """Duplicate an existing asset and metadata."""
        assets = self._load()
        for asset in assets:
            if asset.id == asset_id:
                return self.import_file(Path(asset.file_path), name=f"{asset.name} Copy", kind=asset.kind, tags=list(asset.tags))
        raise KeyError(f"Unknown library asset: {asset_id}")

    def _load(self) -> list[VoiceAsset]:
        """Load all assets from disk."""
        if not self.database_path.exists():
            return []
        raw = json.loads(self.database_path.read_text(encoding="utf-8"))
        return [VoiceAsset(**item) for item in raw]

    def _save(self, assets: list[VoiceAsset]) -> None:
        """Atomically save all assets to disk."""
        temp = self.database_path.with_suffix(".tmp")
        temp.write_text(json.dumps([asdict(asset) for asset in assets], indent=2), encoding="utf-8")
        temp.replace(self.database_path)
