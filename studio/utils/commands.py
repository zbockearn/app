"""Safe subprocess helpers."""
from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CommandResult:
    """Captured command execution result."""

    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


def run_command(command: list[str], cwd: Path | None = None, logger: logging.Logger | None = None, check: bool = True) -> CommandResult:
    """Run a command without invoking a shell and capture output."""
    if logger:
        logger.info("Running command: %s", " ".join(command))
    completed = subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)
    result = CommandResult(tuple(command), completed.returncode, completed.stdout, completed.stderr)
    if check and completed.returncode != 0:
        message = f"Command failed ({completed.returncode}): {' '.join(command)}\n{completed.stderr}"
        if logger:
            logger.error(message)
        raise RuntimeError(message)
    return result
