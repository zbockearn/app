"""End-to-end bootstrap orchestration for CosyVoice2 Ultra."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from pprint import pformat

from studio.cache.model_cache import ModelCacheManager, ModelCacheResult
from studio.configs.settings import AppSettings, PathSettings
from studio.runtime.dependencies import DependencyInstaller
from studio.runtime.environment import RuntimeDetector, RuntimeInfo
from studio.runtime.git_manager import GitManager
from studio.utils.logging import configure_logging


@dataclass(frozen=True)
class BootstrapResult:
    """Bootstrap output paths and diagnostics."""

    runtime: RuntimeInfo
    model: ModelCacheResult
    official_repo: Path


class Bootstrapper:
    """Prepare dependencies, official backend, model cache, and diagnostics."""

    def __init__(self, settings: AppSettings) -> None:
        """Initialize bootstrap services via explicit dependencies."""
        self.settings = settings
        self.logger = configure_logging(settings.paths.logs_root, settings.debug)
        self.git = GitManager(self.logger)
        self.dependencies = DependencyInstaller(self.logger)
        self.models = ModelCacheManager(settings.paths.cache_root, self.logger)
        self.runtime = RuntimeDetector()

    @classmethod
    def from_project_root(cls, root: Path, debug: bool = False) -> "Bootstrapper":
        """Create a bootstrapper rooted at a project directory."""
        return cls(AppSettings(paths=PathSettings.from_root(root), debug=debug))

    def run(self, install_dependencies: bool = True) -> BootstrapResult:
        """Run the complete foundation bootstrap workflow."""
        for directory in (self.settings.paths.cache_root, self.settings.paths.logs_root, self.settings.paths.outputs_root):
            directory.mkdir(parents=True, exist_ok=True)
        self.logger.info("Starting CosyVoice2 Ultra bootstrap")
        if install_dependencies:
            self.dependencies.install_requirements(self.settings.paths.root / "requirements.txt")
        self.git.ensure_repo(
            self.settings.repository.official_repo_url,
            self.settings.paths.official_root,
            self.settings.repository.official_branch,
        )
        model = self.models.ensure_model(self.settings.model)
        runtime = self.runtime.detect()
        self.logger.info("Runtime diagnostics:\n%s", pformat(runtime.to_dict()))
        self.logger.info("Bootstrap complete")
        return BootstrapResult(runtime=runtime, model=model, official_repo=self.settings.paths.official_root)
