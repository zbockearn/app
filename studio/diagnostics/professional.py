"""Professional realtime system diagnostics."""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DiagnosticsSnapshot:
    """Realtime diagnostics shown in the professional dashboard."""

    gpu_usage_percent: float | None
    gpu_temperature_c: float | None
    vram_used_mb: float | None
    vram_total_mb: float | None
    ram_usage_percent: float
    cpu_usage_percent: float
    disk_usage_percent: float
    inference_time_seconds: float
    average_generation_speed: float
    current_queue: int
    completed_jobs: int
    failed_jobs: int
    current_model: str
    torch_version: str | None
    cuda_version: str | None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable diagnostics payload."""
        return asdict(self)


class ProfessionalDiagnostics:
    """Collect CPU, memory, disk, GPU, and generation state metrics."""

    def snapshot(self, root: Path, queue_size: int = 0, completed: int = 0, failed: int = 0, inference_time: float = 0.0, speed: float = 0.0, model: str = "CosyVoice2-0.5B") -> DiagnosticsSnapshot:
        """Return current system and application metrics."""
        gpu = self._gpu()
        return DiagnosticsSnapshot(
            gpu_usage_percent=gpu.get("usage"),
            gpu_temperature_c=gpu.get("temperature"),
            vram_used_mb=gpu.get("vram_used"),
            vram_total_mb=gpu.get("vram_total"),
            ram_usage_percent=self._ram_percent(),
            cpu_usage_percent=self._cpu_percent(),
            disk_usage_percent=shutil.disk_usage(root).used / shutil.disk_usage(root).total * 100,
            inference_time_seconds=round(inference_time, 3),
            average_generation_speed=round(speed, 3),
            current_queue=queue_size,
            completed_jobs=completed,
            failed_jobs=failed,
            current_model=model,
            torch_version=self._torch_version(),
            cuda_version=self._cuda_version(),
        )

    def _gpu(self) -> dict[str, float]:
        """Read NVIDIA GPU metrics when nvidia-smi is available."""
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                check=False,
                text=True,
                capture_output=True,
            )
            if result.returncode != 0 or not result.stdout.strip():
                return {}
            values = [float(part.strip()) for part in result.stdout.splitlines()[0].split(",")]
            return {"usage": values[0], "temperature": values[1], "vram_used": values[2], "vram_total": values[3]}
        except Exception:
            return {}

    def _ram_percent(self) -> float:
        """Return RAM usage percentage."""
        try:
            import psutil

            return float(psutil.virtual_memory().percent)
        except Exception:
            return 0.0

    def _cpu_percent(self) -> float:
        """Return CPU usage percentage."""
        try:
            import psutil

            return float(psutil.cpu_percent(interval=0.0))
        except Exception:
            return 0.0

    def _torch_version(self) -> str | None:
        """Return torch version when installed."""
        try:
            import torch

            return torch.__version__
        except Exception:
            return None

    def _cuda_version(self) -> str | None:
        """Return CUDA version reported by torch when installed."""
        try:
            import torch

            return torch.version.cuda
        except Exception:
            return None
