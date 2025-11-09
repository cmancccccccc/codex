"""Verschlüsseltes Speichermanagement für Kreditkartendaten."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Iterable, List

from .encryption import EncryptionError, decrypt_mastercard_data, encrypt_mastercard_data

logger = logging.getLogger(__name__)

DEFAULT_STORAGE_PATH = Path("data/cc_store.enc")


class CardStorage:
    """Manage encrypted virtual card datasets on disk."""

    def __init__(self, storage_path: Path = DEFAULT_STORAGE_PATH) -> None:
        self._storage_path = storage_path
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def storage_path(self) -> Path:
        return self._storage_path

    def _read_encrypted(self) -> bytes | None:
        if not self._storage_path.exists():
            return None
        return self._storage_path.read_bytes()

    def _write_encrypted(self, data: bytes) -> None:
        temp_path = self._storage_path.with_suffix(".tmp")
        temp_path.write_bytes(data)
        temp_path.replace(self._storage_path)

    def load_records(self, key: bytes) -> List[Dict[str, str]]:
        """Load and decrypt records. Returns an empty list when no data is present."""

        encrypted_blob = self._read_encrypted()
        if encrypted_blob is None:
            logger.info("Keine verschlüsselten Datensätze vorhanden.")
            return []
        try:
            payload = decrypt_mastercard_data(encrypted_blob, key)
        except EncryptionError:
            logger.exception("Entschlüsselung der Datenbank fehlgeschlagen")
            raise
        if not isinstance(payload, dict) or "records" not in payload:
            raise EncryptionError("Unerwartetes Datenformat im Speicher.")
        records = payload["records"]
        if not isinstance(records, list):
            raise EncryptionError("Datensatzliste konnte nicht gelesen werden.")
        logger.info("%s Datensätze geladen", len(records))
        return records

    def save_records(self, records: Iterable[Dict[str, str]], key: bytes) -> None:
        payload = {"records": list(records)}
        encrypted_blob = encrypt_mastercard_data(payload, key)
        self._write_encrypted(encrypted_blob)
        logger.info("%s Datensätze gespeichert", len(payload["records"]))

    def add_record(self, record: Dict[str, str], key: bytes) -> None:
        records = self.load_records(key)
        records.append(record)
        self.save_records(records, key)

    def update_record(self, identifier: str, updates: Dict[str, str], key: bytes) -> None:
        records = self.load_records(key)
        for entry in records:
            if entry.get("identifier") == identifier:
                entry.update(updates)
                break
        else:  # pragma: no cover - fallback path
            raise KeyError(f"Kein Datensatz mit ID {identifier} gefunden")
        self.save_records(records, key)


__all__ = ["CardStorage", "DEFAULT_STORAGE_PATH"]
