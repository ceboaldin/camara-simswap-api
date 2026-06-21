"""Seeded subscriber data and deterministic authorization-code derivation.

This module is the single source of truth for the mock's business data. All
values are fixed, in-repository fixtures (Constitution Principles VII and VIII):
the service performs no external lookups and produces identical outputs for
identical inputs. The "hours ago" recency values are reference data only and are
never derived from the current time (spec FR-022).
"""

from __future__ import annotations

import hashlib
import re

#: Seeded subscribers keyed by E.164 phone number. The value is the number of
#: hours since the last SIM swap, or ``None`` for a number that never swapped.
SEEDED_SUBSCRIBERS: dict[str, int | None] = {
    "+12345550100": 2,  # last SIM swap 2 hours ago
    "+12345550101": 50,  # last SIM swap 50 hours ago
    "+12345550102": None,  # never swapped
}

#: Pattern for a well-formed E.164 phone number (leading "+" then 1–15 digits).
_E164_PATTERN = re.compile(r"^\+[1-9]\d{1,14}$")


def is_valid_e164(phone_number: str) -> bool:
    """Return whether ``phone_number`` is a syntactically valid E.164 number.

    Args:
        phone_number: The candidate phone number to validate.

    Returns:
        ``True`` if the value matches the E.164 format, otherwise ``False``.
    """
    return bool(_E164_PATTERN.match(phone_number))


def derive_auth_code(phone_number: str) -> str:
    """Derive a deterministic authorization code for a phone number.

    The code is a stable hash digest of the phone number, so identical input
    always yields identical output and no randomness is involved (spec FR-003).

    Args:
        phone_number: The E.164 phone number to derive a code for.

    Returns:
        A deterministic, URL-safe authorization code string.
    """
    digest = hashlib.sha256(phone_number.encode("utf-8")).hexdigest()
    return f"auth-{digest[:32]}"


def is_seeded_subscriber(phone_number: str) -> bool:
    """Return whether ``phone_number`` exists in the seeded dataset.

    Args:
        phone_number: The E.164 phone number to look up.

    Returns:
        ``True`` if the number is part of the seeded dataset.
    """
    return phone_number in SEEDED_SUBSCRIBERS


def evaluate_sim_swap(phone_number: str, max_age: int | None) -> bool:
    """Decide whether a SIM swap occurred within the requested window.

    The decision is fully deterministic and derived solely from the seeded
    dataset and ``max_age`` (spec FR-012 through FR-015):

    * A never-swapped number always returns ``False``.
    * When ``max_age`` is provided, the result is ``max_age >= hours_ago``.
    * When ``max_age`` is omitted (``None``), the window is treated as unbounded,
      so any number with a recorded swap returns ``True``.

    Args:
        phone_number: A phone number known to be present in the seeded dataset.
        max_age: The recency window in hours, or ``None`` for an unbounded window.

    Returns:
        ``True`` if a SIM swap occurred within the window, otherwise ``False``.

    Raises:
        KeyError: If ``phone_number`` is not in the seeded dataset. Callers MUST
            check :func:`is_seeded_subscriber` first and return ``404`` otherwise.
    """
    hours_ago = SEEDED_SUBSCRIBERS[phone_number]
    if hours_ago is None:
        return False
    if max_age is None:
        return True
    return max_age >= hours_ago

