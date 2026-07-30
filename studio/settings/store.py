"""Persistent project settings store."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal


@dataclass
class ProjectSettings:
    """Professional user-configurable studio settings."""

    theme: str = "Dark Glass"
    performance: Literal["Balanced", "Quality", "Speed"] = "Balanced"
    gpu_memory_fraction: float = 0.92
    cache_backend: Literal["content", "drive", "local"] = "content"
    download_retries: int = 3
    languages: list[str] = field(default_factory=lambda: ["auto", "en", "zh", "ur", "hi"])
    mastering_enabled: bool = True
    diagnostics_refresh_seconds: int = 3
    log_level: str = "INFO"
    export_format: Literal["wav", "mp3", "flac", "ogg"] = "wav"
    export_bitrate: str = "192k"


class SettingsStore:
    """Automatically persist and load project settings."""

    def __init__(self, path: Path) -> None:
        """Initialize settings file path."""
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> ProjectSettings:
        """Load settings or create defaults."""
        if not self.path.exists():
            settings = ProjectSettings()
            self.save(settings)
            return settings
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return ProjectSettings(**data)

    def save(self, settings: ProjectSettings) -> None:
        """Persist settings atomically."""
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")
        temp.replace(self.path)
