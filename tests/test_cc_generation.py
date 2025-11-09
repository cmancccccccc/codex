from __future__ import annotations

from datetime import date

from src.cc_generation import (
    CARD_NUMBER_PATTERN,
    CVC_PATTERN,
    EXPIRY_PATTERN,
    VirtualCard,
    create_virtual_cc,
    generate_id,
    generate_virtual_cc,
    validate_cc_data,
)


def test_generate_virtual_cc_produces_valid_data() -> None:
    number, expiry, cvc = generate_virtual_cc()
    assert CARD_NUMBER_PATTERN.match(number)
    assert EXPIRY_PATTERN.match(expiry)
    assert CVC_PATTERN.match(cvc)


def test_create_virtual_cc_returns_dataclass() -> None:
    card = create_virtual_cc()
    assert isinstance(card, VirtualCard)
    assert CARD_NUMBER_PATTERN.match(card.number)
    assert card.identifier


def test_validate_cc_data_detects_invalid_expiry() -> None:
    number, expiry, cvc = generate_virtual_cc()
    past_year = (date.today().year - 1) % 100
    invalid_expiry = f"01/{past_year:02d}"
    valid, errors = validate_cc_data(number, invalid_expiry, cvc, enforce_luhn=True)
    assert not valid
    assert "abgelaufen" in ";".join(errors).lower()


def test_generate_id_is_unique() -> None:
    id_one = generate_id()
    id_two = generate_id()
    assert id_one != id_two
