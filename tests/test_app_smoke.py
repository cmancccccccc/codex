from __future__ import annotations

import pytest

from src.app import VirtualCCApp, configure_logging


tkinter = pytest.importorskip("tkinter")
TclError = tkinter.TclError


def test_app_initialisation(monkeypatch) -> None:
    configure_logging()
    try:
        app = VirtualCCApp()
    except TclError as exc:  # pragma: no cover - headless environments
        pytest.skip(f"Tkinter nicht verfügbar: {exc}")
    else:
        app.destroy()
