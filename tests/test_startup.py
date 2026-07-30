"""Startup and runtime smoke tests."""
from studio.runtime.environment import RuntimeDetector
from studio.performance.optimizer import PerformanceOptimizer


def test_runtime_detector_returns_dictionary() -> None:
    """Runtime detector should never require CUDA to succeed."""
    payload = RuntimeDetector().detect().to_dict()
    assert "python" in payload
    assert "ram_gb" in payload


def test_optimizer_selects_t4_profile() -> None:
    """Optimizer should tune known NVIDIA T4 GPUs conservatively."""
    profile = PerformanceOptimizer().profile("Tesla T4", 15)
    assert profile.batch_size == 2
    assert profile.streaming is True
