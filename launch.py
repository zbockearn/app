"""Command-line launcher for CosyVoice2 Ultra foundation and studio UI."""
from __future__ import annotations

import argparse
from pathlib import Path

from studio.runtime.bootstrap import Bootstrapper


def parse_args() -> argparse.Namespace:
    """Parse launcher arguments."""
    parser = argparse.ArgumentParser(description="Bootstrap and launch CosyVoice2 Ultra Studio.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent, help="Project root directory.")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging.")
    parser.add_argument("--skip-install", action="store_true", help="Skip Python dependency installation.")
    parser.add_argument("--ui", action="store_true", help="Launch the professional Gradio studio after bootstrap.")
    parser.add_argument("--share", action="store_true", help="Enable Gradio sharing when explicitly requested.")
    return parser.parse_args()


def main() -> None:
    """Run bootstrap and optionally start the UI."""
    args = parse_args()
    root = args.root.resolve()
    Bootstrapper.from_project_root(root, debug=args.debug).run(install_dependencies=not args.skip_install)
    if args.ui:
        from studio.ui.app import create_app

        create_app(root).launch(server_name="0.0.0.0", server_port=7860, share=args.share)


if __name__ == "__main__":
    main()
