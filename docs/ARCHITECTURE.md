# Architecture Documentation

CosyVoice2 Ultra is a studio layer around the official CosyVoice repository. Upstream source lives under `official/CosyVoice` and is not modified.

- `studio/runtime`: bootstrap, git, dependency, and runtime services.
- `studio/generation`: official backend adapter.
- `studio/ui`: Gradio desktop-style interface.
- `studio/mastering`: offline mastering pipeline.
- `studio/quality`: voice quality reports.
- `studio/diagnostics`: realtime production diagnostics.
- `studio/tasks`: background queue and history.
- `studio/cache`: model and content-addressed smart cache.
- `studio/recovery`: progress and failure recovery.
- `studio/settings`: persistent project settings.
