"""Performance optimization utilities for CosyVoice2 inference sessions."""
from __future__ import annotations

import gc
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class OptimizationProfile:
    """Hardware-specific optimization profile."""

    gpu_name: str
    mixed_precision: bool
    pinned_memory: bool
    batch_size: int
    streaming: bool
    compile_enabled: bool


class PerformanceOptimizer:
    """Select safe runtime optimizations without changing backend code."""

    def profile(self, gpu_name: str | None, vram_gb: float | None) -> OptimizationProfile:
        """Return an automatic optimization profile for known NVIDIA GPUs."""
        name = gpu_name or "CPU"
        upper = name.upper()
        if "A100" in upper:
            return OptimizationProfile(name, True, True, 8, True, True)
        if "L4" in upper:
            return OptimizationProfile(name, True, True, 4, True, True)
        if "T4" in upper:
            return OptimizationProfile(name, True, True, 2, True, False)
        if vram_gb and vram_gb >= 16:
            return OptimizationProfile(name, True, True, 4, True, True)
        return OptimizationProfile(name, False, False, 1, False, False)

    @contextmanager
    def inference_context(self, mixed_precision: bool = True) -> Iterator[None]:
        """Wrap official backend calls with inference-mode and optional AMP."""
        try:
            import torch

            with torch.inference_mode():
                if mixed_precision and torch.cuda.is_available():
                    with torch.autocast(device_type="cuda"):
                        yield
                else:
                    yield
        finally:
            self.cleanup_memory()

    def cleanup_memory(self) -> None:
        """Run Python and CUDA memory cleanup."""
        gc.collect()
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.ipc_collect()
        except Exception:
            return
