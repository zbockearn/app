"""Runtime and hardware diagnostics."""
from __future__ import annotations

import platform
from dataclasses import dataclass, asdict
from typing import Any


@dataclass(frozen=True)
class RuntimeInfo:
    """Detected runtime capabilities."""

    python: str
    platform: str
    ram_gb: float
    torch: str | None
    cuda_available: bool
    cuda_version: str | None
    gpu: str | None
    vram_gb: float | None
    mixed_precision: bool
    torch_compile: bool
    flash_attention: bool

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable diagnostics dictionary."""
        return asdict(self)


class RuntimeDetector:
    """Detect Python, CUDA, GPU, and PyTorch capabilities."""

    def detect(self) -> RuntimeInfo:
        """Collect runtime information without requiring CUDA."""
        torch_version = None
        cuda_available = False
        cuda_version = None
        gpu = None
        vram_gb = None
        mixed_precision = False
        torch_compile = False
        flash_attention = False
        try:
            import torch
            torch_version = torch.__version__
            cuda_available = torch.cuda.is_available()
            cuda_version = torch.version.cuda
            torch_compile = hasattr(torch, "compile")
            if cuda_available:
                index = torch.cuda.current_device()
                props = torch.cuda.get_device_properties(index)
                gpu = props.name
                vram_gb = round(props.total_memory / (1024 ** 3), 2)
                mixed_precision = torch.cuda.is_bf16_supported() or props.major >= 7
                flash_attention = props.major >= 8
        except Exception:
            pass
        return RuntimeInfo(
            python=platform.python_version(),
            platform=platform.platform(),
            ram_gb=self._ram_gb(),
            torch=torch_version,
            cuda_available=cuda_available,
            cuda_version=cuda_version,
            gpu=gpu,
            vram_gb=vram_gb,
            mixed_precision=mixed_precision,
            torch_compile=torch_compile,
            flash_attention=flash_attention,
        )

    def _ram_gb(self) -> float:
        """Return total system RAM in GiB without requiring optional packages."""
        try:
            import psutil

            return round(psutil.virtual_memory().total / (1024 ** 3), 2)
        except Exception:
            try:
                pages = int(getattr(__import__("os"), "sysconf")("SC_PHYS_PAGES"))
                page_size = int(getattr(__import__("os"), "sysconf")("SC_PAGE_SIZE"))
                return round((pages * page_size) / (1024 ** 3), 2)
            except Exception:
                return 0.0
