"""Application settings for CosyVoice2 Ultra."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

CacheBackend = Literal["content", "drive", "local"]


@dataclass(frozen=True)
class RepositorySettings:
    """Git repository configuration used by automated bootstrapping."""

    project_repo_url: str = "https://github.com/zbockearn/app.git"
    project_branch: str = "codex/build-automated-google-colab-ai-studio"
    official_repo_url: str = "https://github.com/FunAudioLLM/CosyVoice.git"
    official_branch: str = "main"


@dataclass(frozen=True)
class ModelSettings:
    """Model artifacts consumed by the official CosyVoice2 inference engine."""

    huggingface_repo_id: str = "FunAudioLLM/CosyVoice2-0.5B"
    local_dir_name: str = "CosyVoice2-0.5B"
    required_files: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class PathSettings:
    """Filesystem paths for the studio runtime."""

    root: Path
    cache_root: Path
    official_root: Path
    logs_root: Path
    outputs_root: Path

    @classmethod
    def from_root(cls, root: Path, cache_root: Path | None = None) -> "PathSettings":
        """Create path settings and resolve all paths."""
        resolved_root = root.resolve()
        resolved_cache = (cache_root or resolved_root / "cache").resolve()
        return cls(
            root=resolved_root,
            cache_root=resolved_cache,
            official_root=resolved_root / "official" / "CosyVoice",
            logs_root=resolved_root / "logs",
            outputs_root=resolved_root / "outputs",
        )


@dataclass(frozen=True)
class AppSettings:
    """Top-level immutable configuration object."""

    paths: PathSettings
    repository: RepositorySettings = field(default_factory=RepositorySettings)
    model: ModelSettings = field(default_factory=ModelSettings)
    debug: bool = False
