"""Application entrypoint for the Code Agent desktop executable."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is importable when launched as `python src/main.py` or frozen via PyInstaller
if not getattr(sys, "frozen", False):
    project_root = Path(__file__).resolve().parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

from src.gui import launch_app

if __name__ == "__main__":
    launch_app()
