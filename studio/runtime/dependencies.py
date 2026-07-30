"""Dependency installation helpers for Colab and local bootstrap."""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from studio.utils.commands import run_command


@dataclass(frozen=True)
class DependencyInstaller:
    """Install Python dependencies with retries."""

    logger: logging.Logger
    retries: int = 3

    def install_requirements(self, requirements: Path) -> None:
        """Install a requirements file if it exists."""
        if not requirements.exists():
            raise FileNotFoundError(f"Missing requirements file: {requirements}")
        self.install(["-r", str(requirements)])

    def install(self, args: list[str]) -> None:
        """Run pip install with retry handling."""
        last_error: Exception | None = None
        for attempt in range(1, self.retries + 1):
            try:
                self.logger.info("pip install attempt %s/%s", attempt, self.retries)
                run_command([sys.executable, "-m", "pip", "install", *args], logger=self.logger)
                return
            except Exception as exc:
                last_error = exc
                self.logger.warning("pip install failed on attempt %s: %s", attempt, exc)
        raise RuntimeError(f"Dependency installation failed after {self.retries} attempts") from last_error
