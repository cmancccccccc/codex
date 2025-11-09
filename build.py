"""Hilfsskript zum Erstellen der portablen Anwendung via PyInstaller."""

from __future__ import annotations

import platform
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).parent


def _format_data_path(source: Path, target: str) -> str:
    separator = ";" if platform.system() == "Windows" else ":"
    return f"{source}{separator}{target}"


def build() -> None:
    pyinstaller_cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name",
        "VirtualCCManager",
        "--add-data",
        _format_data_path(REPO_ROOT / "resources" / "extra_scripts.rar", "resources"),
        "--add-data",
        _format_data_path(REPO_ROOT / "data", "data"),
        str(REPO_ROOT / "src" / "app.py"),
    ]
    subprocess.run(pyinstaller_cmd, check=True)


def main() -> None:
    build()


if __name__ == "__main__":
    main()
