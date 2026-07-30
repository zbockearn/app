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
    """Select safe runtime optimizations without changing backend code.

    This studio is configured for the requested NVIDIA T4 runtime profile.
    Non-T4 GPUs are not used aggressively; they fall back to conservative settings.
    """

    def profile(self, gpu_name: str | None, vram_gb: float | None) -> OptimizationProfile:
        """Return an automatic optimization profile for known NVIDIA GPUs."""
        name = gpu_name or "CPU"
        upper = name.upper()
        if "T4" in upper:
            return OptimizationProfile(name, True, True, 2, True, False)
        return OptimizationProfile(name, False, False, 1, False, False)

    def t4_ready(self, gpu_name: str | None) -> tuple[bool, str]:
        """Return whether the current runtime satisfies the requested T4-only policy."""
        if gpu_name and "T4" in gpu_name.upper():
            return True, "NVIDIA T4 detected and enabled for optimized generation."
        return False, "This project is configured to use only NVIDIA T4 GPU acceleration; non-T4 runtimes use safe fallback settings."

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
