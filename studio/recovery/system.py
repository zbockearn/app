"""Recovery helpers for runtime, cache, model, and generation failures."""
from __future__ import annotations

import json
import traceback
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RecoveryEvent:
    """Recorded recovery event."""

    category: str
    message: str
    action: str
    recovered: bool


class RecoverySystem:
    """Persist progress and convert failures into safe recovery actions."""

    def __init__(self, root: Path) -> None:
        """Initialize recovery files."""
        self.root = root
        self.state_path = root / "cache" / "recovery_state.json"
        self.crash_log = root / "logs" / "crash.log"
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.crash_log.parent.mkdir(parents=True, exist_ok=True)

    def save_progress(self, key: str, payload: dict[str, Any]) -> None:
        """Save user progress so runtime restarts do not lose work."""
        state = self.load_progress()
        state[key] = payload
        temp = self.state_path.with_suffix(".tmp")
        temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temp.replace(self.state_path)

    def load_progress(self) -> dict[str, Any]:
        """Load saved progress."""
        if not self.state_path.exists():
            return {}
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def classify_exception(self, exc: Exception) -> RecoveryEvent:
        """Classify a failure and return a safe recovery action."""
        message = str(exc)
        lower = message.lower()
        if "out of memory" in lower or "cuda" in lower and "memory" in lower:
            return RecoveryEvent("gpu_oom", message, "Clear CUDA cache, reduce batch size, and retry job.", True)
        if "download" in lower or "connection" in lower or "timeout" in lower:
            return RecoveryEvent("network", message, "Resume interrupted download using cached partial files.", True)
        if "checksum" in lower or "corrupt" in lower:
            return RecoveryEvent("corrupted_cache", message, "Invalidate corrupt cache entry and redownload artifact.", True)
        if "model" in lower and "missing" in lower:
            return RecoveryEvent("missing_model", message, "Run model cache bootstrap and retry.", True)
        return RecoveryEvent("generation_failure", message, "Record failure, preserve progress, and allow retry.", True)

    def record_crash(self, exc: Exception) -> RecoveryEvent:
        """Write crash details and return the recovery event."""
        event = self.classify_exception(exc)
        with self.crash_log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(event)) + "\n")
            handle.write(traceback.format_exc() + "\n")
        return event
