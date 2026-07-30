# CosyVoice2 Ultra Studio

CosyVoice2 Ultra is an offline professional studio layer for AI voice generation. It uses the official `FunAudioLLM/CosyVoice` repository as a black-box backend and keeps upstream code isolated under `official/CosyVoice` so future updates remain compatible.

## One-click Colab workflow

1. Open `CosyVoice2_Ultra_Colab.ipynb` in Google Colab.
2. Select **Runtime → Change runtime type → GPU**.
3. Select **Runtime → Run all**.

The notebook clones or updates this project, installs dependencies, clones the official CosyVoice repository, downloads `FunAudioLLM/CosyVoice2-0.5B`, verifies cache presence, prints runtime diagnostics, and launches the professional Gradio studio.

## Local bootstrap and studio launch

```bash
python launch.py --debug --ui
```

Use `--skip-install` when dependencies are already installed. Use `python app.py` to prepare assets and launch the UI directly.

## Studio features in this phase

- Commercial-style dark glassmorphism Gradio interface with header, sidebar, footer, tabs, cards, runtime widgets, waveform preview area, logs, and status indicators.
- Main tabs: Dashboard, Generate Speech, Reference Voices, Voice Library, Voice Analyzer, Long Text, Settings, Diagnostics, Downloads, and Logs.
- Script editor metrics: character count, words, sentences, paragraphs, estimated tokens, estimated speech duration, and reading time.
- Reference voice import/cache/history with microphone or upload inputs, search, favorites-ready metadata, tags, preview paths, and local JSON persistence.
- Local audio analyzer for duration, sample rate, channels, loudness, noise floor, silence, echo likelihood, clipping, dynamic range, pitch, quality score, consistency score, and recommendations.
- Local voice library storage with metadata, categories, tags, favorites, recently used flags, duplicate/delete/import/export-ready storage primitives.
- Long text normalization and sentence-aware chunking for later queue and merge workflows.
- Official CosyVoice adapter that imports and invokes upstream APIs without changing official source code.
- Final-phase production systems: mastering, voice quality reports, realtime diagnostics, performance optimization profiles, smart cache, background job queue, recovery state, rotating logs, persistent settings, and production tests.
- Emotion Intelligence Engine with automatic emotion detection, manual override, blending-ready metadata, speaking styles, prosody, emphasis, breathing, pause planning, multilingual script hints, cached analysis, and prompt-engineering integration with the official backend.

## Architecture

- `studio/runtime`: bootstrap orchestration, dependency installation, git management, and hardware detection.
- `studio/cache`: resumable Hugging Face model cache management.
- `studio/configs`: immutable dataclass settings.
- `studio/ui`: professional Gradio UI and theme assets.
- `studio/audio`: local reference audio quality analyzer.
- `studio/preprocessing`: text normalization, metrics, and smart chunking.
- `studio/storage`: local JSON-backed voice and reference library.
- `studio/generation`: black-box adapter for the official CosyVoice backend.
- `studio/mastering`: peak/LUFS normalization, limiting, compression, fades, trimming, click/DC cleanup, channel/sample-rate/bit-depth conversion, and EQ presets.
- `studio/quality`: detailed generated/reference voice quality reporting.
- `studio/diagnostics`: realtime GPU, VRAM, RAM, CPU, disk, queue, model, Torch, and CUDA metrics.
- `studio/tasks`: background job queue with pause, resume, cancel, and history.
- `studio/recovery`: crash classification and progress persistence.
- `studio/settings`: autosaved professional project settings.
- `studio/emotion`: automatic emotion, style, prosody, emphasis, breathing, pause, dialogue, narration, and multilingual intelligence for expressive official-backend generation.
- `official`: upstream CosyVoice clone target; ignored by git.
- `outputs`, `logs`, `cache`: generated runtime artifacts.

## Safety and compatibility

- Official CosyVoice code is cloned, not reimplemented.
- Shell execution uses argument lists without `shell=True`.
- Secrets and tokens are not embedded.
- Downloads are cached and resumed by Hugging Face Hub.
- The UI fails gracefully when the official backend is not yet installed.

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [Google Colab Guide](docs/COLAB_GUIDE.md)
- [GitHub Workflow](docs/GITHUB_WORKFLOW.md)
- [Troubleshooting Guide](docs/TROUBLESHOOTING.md)
- [FAQ](docs/FAQ.md)
- [Developer Documentation](docs/DEVELOPER.md)
- [Architecture Documentation](docs/ARCHITECTURE.md)
- [Emotion Engine Documentation](docs/EMOTION_ENGINE.md)

## Repository

Source repository: `https://github.com/zbockearn/app` on branch `codex/build-automated-google-colab-ai-studio`.
