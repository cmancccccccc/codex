"""Helpers zum Laden zusätzlicher Module aus RAR-Archiven."""

from __future__ import annotations

import importlib.util
import logging
import os
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Dict, Iterable, Optional

try:  # pragma: no cover - optional dependency import
    import rarfile  # type: ignore[import]
except ImportError as exc:  # pragma: no cover - optional dependency
    rarfile = None  # type: ignore[assignment]
    _RAR_IMPORT_ERROR = exc
else:
    _RAR_IMPORT_ERROR = None

logger = logging.getLogger(__name__)


class RarIntegrationError(RuntimeError):
    """Wird ausgelöst, wenn ein RAR-Archiv nicht verarbeitet werden kann."""


def _require_backend() -> None:
    if rarfile is None:
        raise RarIntegrationError("Python-RAR-Unterstützung ist nicht installiert.") from _RAR_IMPORT_ERROR


def resolve_resource_path(relative_path: str) -> Path:
    """Resolve resource paths for both development and PyInstaller builds."""

    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    resolved = base_path / relative_path
    logger.debug("Resolved resource path %s", resolved)
    return resolved


def ensure_rar_tool_available(possible_paths: Optional[Iterable[Path]] = None) -> None:
    """Ensure that ``rarfile`` has access to an extraction tool on Windows."""

    _require_backend()

    if os.name != "nt":
        return

    if rarfile.UNRAR_TOOL:  # type: ignore[attr-defined]
        candidate = Path(rarfile.UNRAR_TOOL)  # type: ignore[arg-type]
        if candidate.exists():
            return

    paths = list(possible_paths or [])
    for candidate in paths:
        if candidate and candidate.exists():
            rarfile.UNRAR_TOOL = str(candidate)  # type: ignore[attr-defined]
            logger.info("RAR-Tool konfiguriert: %s", candidate)
            return

    raise RarIntegrationError(
        "Unter Windows muss eine kompatible unrar- oder bsdtar-Exe verfügbar sein."
    )


def _extract_module(temp_dir: Path, archive, member_name: str) -> Path:
    try:
        archive.extract(member_name, path=temp_dir)
    except rarfile.Error as exc:  # type: ignore[attr-defined]
        raise RarIntegrationError(f"Modul {member_name} konnte nicht extrahiert werden.") from exc
    extracted_path = temp_dir / member_name
    if not extracted_path.exists():
        raise RarIntegrationError(f"Extrahierte Datei {member_name} fehlt.")
    return extracted_path


def _load_module_from_path(module_name: str, module_path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise RarIntegrationError(f"Konnte Modul {module_name} nicht laden.")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)  # type: ignore[union-attr]
    except Exception as exc:  # noqa: BLE001
        raise RarIntegrationError(f"Fehler beim Import von {module_name}.") from exc
    return module


def load_modules_from_rar(
    module_names: Iterable[str],
    *,
    rar_relative_path: str = "resources/extra_scripts.rar",
    password: Optional[str] = None,
) -> Dict[str, ModuleType]:
    """Load python modules from a RAR archive and return them as a dictionary."""

    _require_backend()

    rar_path = resolve_resource_path(rar_relative_path)
    if not rar_path.exists():
        raise RarIntegrationError(f"RAR-Datei {rar_path} nicht gefunden.")

    if not rarfile.is_rarfile(str(rar_path)):
        raise RarIntegrationError(f"Datei {rar_path} ist kein gültiges RAR-Archiv.")

    modules: Dict[str, ModuleType] = {}
    try:
        with rarfile.RarFile(str(rar_path), pwd=password) as archive:  # type: ignore[attr-defined]
            with tempfile.TemporaryDirectory() as tmp_dir_str:
                temp_dir = Path(tmp_dir_str)
                for module_name in module_names:
                    member_name = f"{module_name}.py"
                    module_path = _extract_module(temp_dir, archive, member_name)
                    modules[module_name] = _load_module_from_path(module_name, module_path)
    except rarfile.BadRarFile as exc:  # type: ignore[attr-defined]
        raise RarIntegrationError("RAR-Archiv ist beschädigt.") from exc
    except rarfile.PasswordRequired as exc:  # type: ignore[attr-defined]
        raise RarIntegrationError("RAR-Archiv erfordert ein Passwort.") from exc

    logger.info("%s Module aus RAR geladen", len(modules))
    return modules


__all__ = [
    "RarIntegrationError",
    "ensure_rar_tool_available",
    "load_modules_from_rar",
    "resolve_resource_path",
]
