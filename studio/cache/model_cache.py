"""Model cache management for resumable Hugging Face downloads."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from studio.configs.settings import ModelSettings


@dataclass(frozen=True)
class ModelCacheResult:
    """Resolved model cache location."""

    repo_id: str
    path: Path
    reused: bool


class ModelCacheManager:
    """Download, reuse, and verify model snapshots."""

    def __init__(self, cache_root: Path, logger: logging.Logger) -> None:
        """Initialize the cache manager."""
        self.cache_root = cache_root
        self.logger = logger

    def ensure_model(self, settings: ModelSettings) -> ModelCacheResult:
        """Ensure the configured model exists locally using resumable downloads."""
        target = self.cache_root / "models" / settings.local_dir_name
        reused = target.exists() and any(target.iterdir())
        target.mkdir(parents=True, exist_ok=True)
        self.logger.info("Ensuring model %s in %s", settings.huggingface_repo_id, target)
        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id=settings.huggingface_repo_id,
            local_dir=str(target),
            local_dir_use_symlinks=False,
            resume_download=True,
        )
        self._verify(target, settings.required_files)
        return ModelCacheResult(settings.huggingface_repo_id, target, reused)

    def _verify(self, path: Path, required_files: tuple[str, ...]) -> None:
        """Verify the model directory contains expected artifacts."""
        if not path.exists() or not any(path.iterdir()):
            raise RuntimeError(f"Model cache is empty: {path}")
        missing = [item for item in required_files if not (path / item).exists()]
        if missing:
            raise RuntimeError(f"Model cache is missing required files: {missing}")
        self.logger.info("Model cache verified: %s", path)
