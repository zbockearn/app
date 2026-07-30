"""Application entrypoint for CosyVoice2 Ultra Studio."""
from __future__ import annotations

from pathlib import Path

from studio.runtime.bootstrap import Bootstrapper
from studio.ui.app import create_app


def main() -> None:
    """Prepare backend assets and launch the professional Gradio studio."""
    root = Path(__file__).resolve().parent
    Bootstrapper.from_project_root(root).run(install_dependencies=False)
    create_app(root).launch(server_name="0.0.0.0", server_port=7860, share=False)


if __name__ == "__main__":
    main()
