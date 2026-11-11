import math
from fractions import Fraction

import pytest

from apollonian_disks import MAX_RATIONAL_LENGTH, format_rational, parse_rational
from apollonian_disks.disks import to_fraction


def test_parses_integers_and_fractions():
    assert parse_rational("5") == 5
    assert parse_rational("-7/3") == Fraction(-7, 3)
    assert parse_rational("6/4") == Fraction(3, 2)


@pytest.mark.parametrize(
    "text",
    ["", "1.5", "1e3", " 1", "1 ", "1\n", "1/0", "+1", "1/-2", "1_000", "٣", "Infinity", "1/2/3"],
)
def test_rejects_text_that_is_not_an_exact_rational(text):
    with pytest.raises(ValueError, match="not an exact rational"):
        parse_rational(text)


def test_formats_in_lowest_terms_with_the_sign_on_the_numerator():
    assert format_rational(Fraction(6, -4)) == "-3/2"
    assert format_rational(Fraction(5, 1)) == "5"
    assert parse_rational(format_rational(Fraction(-22, 7))) == Fraction(-22, 7)


def test_the_limit_on_one_value_is_1024_characters():
    assert MAX_RATIONAL_LENGTH == 1024
    assert parse_rational("1" * 1024) == int("1" * 1024)
    assert parse_rational("-" + "1" * 1023) < 0
    with pytest.raises(ValueError, match="limit is 1024"):
        parse_rational("1" * 1025)
    with pytest.raises(ValueError, match="limit is 1024"):
        format_rational(Fraction(10**1024))


def test_to_fraction_takes_the_same_value_from_an_int_a_fraction_and_a_string():
    assert to_fraction(3) == to_fraction(Fraction(3)) == to_fraction("3") == to_fraction("6/2")


@pytest.mark.parametrize("value", [0.5, 2.0, True, None, math.inf, math.nan, [1]])
def test_to_fraction_rejects_inexact_values(value):
    with pytest.raises(ValueError, match="not an exact input"):
        to_fraction(value)
