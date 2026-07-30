"""Logging utilities with colored console output and rotating log files."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
try:
    from rich.logging import RichHandler
except Exception:
    RichHandler = None  # type: ignore[assignment]

LOG_FILES = {
    "application": "application.log",
    "generation": "generation.log",
    "error": "error.log",
    "performance": "performance.log",
    "crash": "crash.log",
    "debug": "debug.log",
}


def configure_logging(log_dir: Path, debug: bool = False) -> logging.Logger:
    """Configure application logging and return the root studio logger."""
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("cosyvoice2_ultra")
    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    app_handler = _rotating_handler(log_dir / LOG_FILES["application"], logging.DEBUG, formatter)
    legacy_handler = _rotating_handler(log_dir / "studio.log", logging.DEBUG, formatter)
    error_handler = _rotating_handler(log_dir / LOG_FILES["error"], logging.ERROR, formatter)
    debug_handler = _rotating_handler(log_dir / LOG_FILES["debug"], logging.DEBUG, formatter)

    if RichHandler is not None:
        console_handler = RichHandler(rich_tracebacks=debug, show_time=True, show_level=True, show_path=False)
    else:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.DEBUG if debug else logging.INFO)

    for handler in (app_handler, legacy_handler, error_handler, debug_handler, console_handler):
        logger.addHandler(handler)
    logger.propagate = False
    return logger


def get_named_logger(name: str, log_dir: Path, level: int = logging.INFO) -> logging.Logger:
    """Return a rotating named logger for generation or performance events."""
    if name not in LOG_FILES:
        raise ValueError(f"Unsupported log stream: {name}")
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"cosyvoice2_ultra.{name}")
    logger.setLevel(level)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    logger.addHandler(_rotating_handler(log_dir / LOG_FILES[name], level, formatter))
    logger.propagate = False
    return logger


def _rotating_handler(path: Path, level: int, formatter: logging.Formatter) -> RotatingFileHandler:
    """Create a rotating UTF-8 file handler."""
    handler = RotatingFileHandler(path, maxBytes=5_000_000, backupCount=5, encoding="utf-8")
    handler.setLevel(level)
    handler.setFormatter(formatter)
    return handler
