# Installation Guide

## Colab

Open `CosyVoice2_Ultra_Colab.ipynb`, select GPU runtime, and run all cells. The notebook clones this project, pulls updates, installs dependencies, clones the official CosyVoice repository, downloads model artifacts, and launches Gradio.

## Local

```bash
python -m pip install -r requirements.txt
python launch.py --debug --ui
```

Use `--skip-install` when dependencies are already available.

## Repository

Source repository: `https://github.com/zbockearn/app` on branch `codex/build-automated-google-colab-ai-studio`.
