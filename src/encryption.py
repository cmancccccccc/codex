"""MasterCard 3DES encryption helpers."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict

try:  # pragma: no cover - optional dependency import
    from Crypto.Cipher import DES3  # type: ignore[import]
    from Crypto.Random import get_random_bytes  # type: ignore[import]
except ImportError as exc:  # pragma: no cover - optional dependency
    DES3 = None  # type: ignore[assignment]
    get_random_bytes = None  # type: ignore[assignment]
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None

logger = logging.getLogger(__name__)

BLOCK_SIZE = 8


class EncryptionError(RuntimeError):
    """Raised when encryption or decryption fails."""


def _require_backend() -> None:
    if DES3 is None or get_random_bytes is None:
        raise EncryptionError("PyCryptodome ist nicht installiert.") from _IMPORT_ERROR


def _prepare_key(key: bytes) -> bytes:
    _require_backend()
    if len(key) not in (16, 24):
        raise EncryptionError("Schlüssel muss 16 oder 24 Byte lang sein.")
    try:
        adjusted = DES3.adjust_key_parity(key)  # type: ignore[union-attr]
    except ValueError as exc:  # pragma: no cover - passthrough Fehlerfall
        raise EncryptionError("Ungültiger 3DES-Schlüssel.") from exc
    return adjusted


def _pad(data: bytes) -> bytes:
    padding_length = BLOCK_SIZE - len(data) % BLOCK_SIZE
    return data + bytes([padding_length] * padding_length)


def _unpad(data: bytes) -> bytes:
    if not data:
        raise EncryptionError("Leerer Datenblock kann nicht entpackt werden.")
    padding_length = data[-1]
    if padding_length < 1 or padding_length > BLOCK_SIZE:
        raise EncryptionError("Ungültiges Padding erkannt.")
    return data[:-padding_length]


def encrypt_mastercard_data(data: Dict[str, Any], key: bytes) -> bytes:
    """Encrypt a dictionary using 3DES in CBC mode.

    The returned blob contains the IV followed by the ciphertext.
    """

    prepared_key = _prepare_key(key)
    _require_backend()
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    padded = _pad(raw)
    iv = get_random_bytes(BLOCK_SIZE)  # type: ignore[arg-type]
    try:
        cipher = DES3.new(prepared_key, DES3.MODE_CBC, iv)  # type: ignore[attr-defined]
        encrypted = cipher.encrypt(padded)
    except ValueError as exc:
        raise EncryptionError("Fehler bei der Verschlüsselung.") from exc
    payload = iv + encrypted  # type: ignore[operator]
    logger.info("Datensatz erfolgreich verschlüsselt (%s Bytes)", len(payload))
    return payload


def decrypt_mastercard_data(encrypted_data: bytes, key: bytes) -> Dict[str, Any]:
    """Decrypt a blob produced by :func:`encrypt_mastercard_data`."""

    if len(encrypted_data) <= BLOCK_SIZE:
        raise EncryptionError("Verschlüsselte Daten sind zu kurz.")
    prepared_key = _prepare_key(key)
    _require_backend()
    iv, ciphertext = encrypted_data[:BLOCK_SIZE], encrypted_data[BLOCK_SIZE:]
    try:
        cipher = DES3.new(prepared_key, DES3.MODE_CBC, iv)  # type: ignore[attr-defined]
        decrypted = cipher.decrypt(ciphertext)
    except ValueError as exc:
        raise EncryptionError("Fehler bei der Entschlüsselung.") from exc
    unpadded = _unpad(decrypted)
    try:
        data = json.loads(unpadded.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise EncryptionError("Entschlüsselte Daten konnten nicht gelesen werden.") from exc
    logger.info("Datensatz erfolgreich entschlüsselt")
    return data


__all__ = [
    "EncryptionError",
    "decrypt_mastercard_data",
    "encrypt_mastercard_data",
]
