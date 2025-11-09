"""Utilities for virtual credit card generation and validation."""

from __future__ import annotations

import logging
import random
import re
import secrets
import uuid
from dataclasses import dataclass
from datetime import date
from typing import List, Tuple

logger = logging.getLogger(__name__)

CARD_NUMBER_PATTERN = re.compile(r"^\d{16}$")
EXPIRY_PATTERN = re.compile(r"^(0[1-9]|1[0-2])/\d{2}$")
CVC_PATTERN = re.compile(r"^\d{3}$")


@dataclass(frozen=True)
class VirtualCard:
    """Simple container describing a virtual credit card."""

    identifier: str
    number: str
    expiry_date: str
    cvc: str


def _luhn_checksum(number: str) -> int:
    """Return the Luhn checksum for the provided number."""

    digits = [int(char) for char in number]
    checksum = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10


def generate_id() -> str:
    """Generate a cryptographically strong identifier for new cards."""

    identifier = uuid.uuid4().hex
    logger.debug("Generated card identifier %s", identifier)
    return identifier


def _generate_card_number(enforce_luhn: bool) -> str:
    """Generate a pseudo-random 16 digit number that optionally satisfies Luhn."""

    while True:
        prefix = random.randint(51, 55)
        body = "".join(str(random.randint(0, 9)) for _ in range(13))
        candidate = f"{prefix}{body}"
        if not enforce_luhn:
            return candidate
        checksum_digit = (10 - _luhn_checksum(candidate + "0")) % 10
        number = candidate + str(checksum_digit)
        if _luhn_checksum(number) == 0:
            logger.debug("Generated Luhn compliant card number %s", number)
            return number


def _generate_expiry(months_ahead_min: int = 6, months_ahead_max: int = 60) -> str:
    """Generate a realistic expiration date in MM/YY format."""

    months_ahead = random.randint(months_ahead_min, months_ahead_max)
    today = date.today()
    year = today.year + (today.month - 1 + months_ahead) // 12
    month = (today.month - 1 + months_ahead) % 12 + 1
    expiry = f"{month:02d}/{year % 100:02d}"
    logger.debug("Generated expiry date %s", expiry)
    return expiry


def _generate_cvc() -> str:
    """Generate a three digit CVC code."""

    cvc = f"{secrets.randbelow(1000):03d}"
    logger.debug("Generated CVC %s", cvc)
    return cvc


def generate_virtual_cc(enforce_luhn: bool = True) -> Tuple[str, str, str]:
    """Generate virtual credit card data.

    Args:
        enforce_luhn: When set to ``True`` a valid Luhn checksum is ensured.

    Returns:
        Tuple of card number, expiry date, and CVC.
    """

    number = _generate_card_number(enforce_luhn=enforce_luhn)
    expiry = _generate_expiry()
    cvc = _generate_cvc()
    return number, expiry, cvc


def create_virtual_cc(enforce_luhn: bool = True) -> VirtualCard:
    """Create a :class:`VirtualCard` containing generated data."""

    number, expiry, cvc = generate_virtual_cc(enforce_luhn=enforce_luhn)
    card = VirtualCard(generate_id(), number, expiry, cvc)
    logger.info("Created virtual card %s", card.identifier)
    return card


def _parse_expiry(expiry_date: str) -> date:
    month, year = expiry_date.split("/")
    year_full = 2000 + int(year)
    return date(year_full, int(month), 1)


def validate_cc_data(
    cc_number: str,
    expiry_date: str,
    cvc: str,
    *,
    enforce_luhn: bool = False,
    allow_expired: bool = False,
) -> Tuple[bool, List[str]]:
    """Validate the provided credit card details.

    Args:
        cc_number: Candidate credit card number.
        expiry_date: Expiry date in ``MM/YY`` format.
        cvc: Three digit card verification code.
        enforce_luhn: Enable strict checksum validation.
        allow_expired: When ``True`` skip expiration checks.

    Returns:
        A tuple consisting of ``(is_valid, error_messages)``.
    """

    errors: List[str] = []
    if not CARD_NUMBER_PATTERN.match(cc_number):
        errors.append("Kartennummer muss aus genau 16 Ziffern bestehen.")
    elif enforce_luhn and _luhn_checksum(cc_number) != 0:
        errors.append("Kartennummer besteht Luhn-Prüfung nicht.")

    if not EXPIRY_PATTERN.match(expiry_date):
        errors.append("Ablaufdatum muss im Format MM/YY vorliegen.")
    else:
        try:
            expiry = _parse_expiry(expiry_date)
            today = date.today().replace(day=1)
            if not allow_expired and expiry < today:
                errors.append("Karte ist abgelaufen.")
        except ValueError as exc:
            logger.exception("Ungültiges Ablaufdatum: %s", exc)
            errors.append("Ablaufdatum konnte nicht verarbeitet werden.")

    if not CVC_PATTERN.match(cvc):
        errors.append("CVC muss aus genau 3 Ziffern bestehen.")

    is_valid = not errors
    if is_valid:
        logger.info("Kartendaten erfolgreich validiert")
    else:
        logger.warning("Kartendaten ungültig: %s", errors)
    return is_valid, errors


__all__ = [
    "VirtualCard",
    "create_virtual_cc",
    "generate_id",
    "generate_virtual_cc",
    "validate_cc_data",
]
