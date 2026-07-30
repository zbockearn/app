"""Black-box adapter around the official CosyVoice2 backend."""
from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class GenerationRequest:
    """Voice generation request passed to the official backend adapter."""

    text: str
    prompt_text: str = ""
    reference_audio: Path | None = None
    language: str = "auto"
    seed: int | None = None
    speed: float = 1.0
    temperature: float = 0.8
    top_p: float = 0.8
    top_k: int = 25
    emotion_prompt: str = ""


class CosyVoiceBackendAdapter:
    """Invoke official CosyVoice APIs without modifying upstream source."""

    def __init__(self, official_root: Path, model_dir: Path) -> None:
        """Store official repository and model locations."""
        self.official_root = official_root
        self.model_dir = model_dir
        self._engine: Any | None = None

    def available(self) -> bool:
        """Return whether the official backend appears importable."""
        return self.official_root.exists() and (self.official_root / "cosyvoice").exists()

    def load(self) -> Any:
        """Load the official CosyVoice2 engine lazily."""
        if self._engine is not None:
            return self._engine
        if not self.available():
            raise RuntimeError("Official CosyVoice repository is not installed. Run launch.py first.")
        sys.path.insert(0, str(self.official_root)) if str(self.official_root) not in sys.path else None
        module = importlib.import_module("cosyvoice.cli.cosyvoice")
        engine_class = getattr(module, "CosyVoice2", None) or getattr(module, "CosyVoice", None)
        if engine_class is None:
            raise RuntimeError("Official CosyVoice engine class was not found in upstream repository.")
        self._engine = engine_class(str(self.model_dir))
        return self._engine

    def generate_zero_shot(self, request: GenerationRequest, output_path: Path) -> Path:
        """Generate speech through the official zero-shot API and save the first waveform."""
        try:
            engine = self.load()
            method: Callable[..., Any] = getattr(engine, "inference_zero_shot")
            text = f"{request.emotion_prompt}\n\n{request.text}".strip() if request.emotion_prompt else request.text
            prompt_text = f"{request.emotion_prompt} {request.prompt_text}".strip() if request.emotion_prompt else request.prompt_text
            results = method(text, prompt_text, str(request.reference_audio) if request.reference_audio else None, stream=False)
            first = next(iter(results)) if not isinstance(results, dict) else results
            waveform = first.get("tts_speech") if isinstance(first, dict) else first
            self._save_waveform(waveform, output_path)
            return output_path
        except Exception as exc:
            raise RuntimeError(f"Official CosyVoice2 generation failed: {exc}") from exc

    def _save_waveform(self, waveform: Any, output_path: Path) -> None:
        """Persist waveform tensors or arrays as a WAV file."""
        import numpy as np
        import soundfile as sf

        output_path.parent.mkdir(parents=True, exist_ok=True)
        data = waveform.detach().cpu().numpy() if hasattr(waveform, "detach") else np.asarray(waveform)
        data = np.squeeze(data)
        sf.write(output_path, data, 22050)
