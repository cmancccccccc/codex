from __future__ import annotations

import pytest

from src.encryption import decrypt_mastercard_data, encrypt_mastercard_data

DES3 = pytest.importorskip("Crypto.Cipher.DES3")  # noqa: F841


def test_encrypt_decrypt_roundtrip() -> None:
    key = b"0" * 16
    payload = {"records": [{"identifier": "1", "number": "1234567890123452"}]}
    encrypted = encrypt_mastercard_data(payload, key)
    assert encrypted != b""
    decrypted = decrypt_mastercard_data(encrypted, key)
    assert decrypted == payload


def test_decrypt_with_wrong_key_fails() -> None:
    key = b"1" * 16
    wrong_key = b"2" * 16
    payload = {"value": "secret"}
    encrypted = encrypt_mastercard_data(payload, key)
    with pytest.raises(Exception):
        decrypt_mastercard_data(encrypted, wrong_key)
