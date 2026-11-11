"""Exact Kocik disks: circles, half-planes and points in rational coordinates."""

from __future__ import annotations

import re
from fractions import Fraction

MAX_RATIONAL_LENGTH = 1024
"""The longest rational string read or written, counting sign, slash and denominator."""

_RATIONAL = re.compile(r"(-?[0-9]+)(?:/([0-9]+))?")


def _check_length(length: int) -> None:
    if length > MAX_RATIONAL_LENGTH:
        raise ValueError(
            f"An exact value is {length} characters long; the limit is {MAX_RATIONAL_LENGTH}. "
            "Values this long usually come from applying many transforms in a row."
        )


def parse_rational(text: str) -> Fraction:
    """Read an integer or numerator/denominator such as "-7/3", and nothing else."""
    # Checked first, so an oversized input is never converted to an int.
    _check_length(len(text))
    match = _RATIONAL.fullmatch(text)
    denominator = 1 if match is None or match[2] is None else int(match[2])
    if match is None or denominator == 0:
        raise ValueError(
            f'"{text}" is not an exact rational; expected an integer or '
            'numerator/denominator such as "-7/3".'
        )
    return Fraction(int(match[1]), denominator)


def format_rational(value: Fraction) -> str:
    """Write lowest terms, sign on the numerator, no "/1"."""
    # bit_length()/4 undercounts decimal digits, so this never refuses a legal value,
    # and it keeps str() away from ints beyond CPython's own conversion limit.
    if (value.numerator.bit_length() + value.denominator.bit_length()) // 4 > MAX_RATIONAL_LENGTH:
        _check_length(MAX_RATIONAL_LENGTH + 1)
    text = str(value)
    _check_length(len(text))
    return text


def to_fraction(value: object, name: str = "value") -> Fraction:
    """Convert an int, Fraction or rational string. Floats and bools are refused."""
    if isinstance(value, str):
        return parse_rational(value)
    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        raise ValueError(
            f"{value!r} is not an exact input for {name}; pass an int, a Fraction, "
            'or a rational string such as "1/10".'
        )
    return Fraction(value)
