"""Smoke tests for audio mastering."""
from pathlib import Path
import pytest

np = pytest.importorskip("numpy")
sf = pytest.importorskip("soundfile")

from studio.mastering.engine import MasteringEngine, MasteringOptions


def test_mastering_writes_output(tmp_path: Path) -> None:
    """Mastering should create an output WAV and report operations."""
    sample_rate = 16000
    t = np.linspace(0, 0.25, sample_rate // 4)
    audio = 0.1 * np.sin(2 * np.pi * 220 * t)
    source = tmp_path / "input.wav"
    output = tmp_path / "output.wav"
    sf.write(source, audio, sample_rate)
    report = MasteringEngine().master(source, output, MasteringOptions(target_lufs=None, sample_rate=22050))
    assert output.exists()
    assert report.sample_rate == 22050
    assert "peak_normalization" in report.operations
