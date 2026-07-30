"""Git repository management for project and official backend repositories."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from studio.utils.commands import run_command


@dataclass(frozen=True)
class GitManager:
    """Clone, update, and checkout git repositories."""

    logger: logging.Logger

    def ensure_repo(self, url: str, destination: Path, branch: str = "main") -> None:
        """Clone or update a repository and checkout the requested branch."""
        destination.parent.mkdir(parents=True, exist_ok=True)
        if (destination / ".git").exists():
            run_command(["git", "fetch", "--all", "--prune"], cwd=destination, logger=self.logger)
            run_command(["git", "checkout", branch], cwd=destination, logger=self.logger)
            run_command(["git", "pull", "--ff-only", "origin", branch], cwd=destination, logger=self.logger, check=False)
        else:
            run_command(["git", "clone", "--recursive", "--branch", branch, url, str(destination)], logger=self.logger)
        run_command(["git", "submodule", "update", "--init", "--recursive"], cwd=destination, logger=self.logger, check=False)
