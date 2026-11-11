"""Apollonian packings: Descartes completion and the packing graph."""

from __future__ import annotations

import math
from collections.abc import Sequence
from fractions import Fraction
from itertools import combinations

from .disks import DiskKey, KocikDisk


def _sqrt(value: Fraction) -> Fraction:
    if value < 0:
        raise ValueError(f"Cannot take the square root of the negative value {value}.")
    numerator = math.isqrt(value.numerator)
    denominator = math.isqrt(value.denominator)
    if numerator**2 != value.numerator or denominator**2 != value.denominator:
        # No floating-point fallback: an approximate root would be rejected
        # later by the exact tangency checks, silently dropping geometry.
        raise ValueError(
            f"{value} has no exact rational square root; irrational values are not supported."
        )
    return Fraction(numerator, denominator)


def _complex_sqrt(re: Fraction, im: Fraction) -> tuple[Fraction, Fraction]:
    if im == 0:
        return (_sqrt(re), Fraction(0)) if re >= 0 else (Fraction(0), _sqrt(-re))
    modulus = _sqrt(re * re + im * im)
    root_im = _sqrt((modulus - re) / 2)
    return _sqrt((modulus + re) / 2), -root_im if im < 0 else root_im


def compute_descartes_candidates(disks: Sequence[KocikDisk]) -> list[KocikDisk]:
    """The disks tangent to all three given disks, by the complex Descartes theorem.

    Returns none, one or two disks, each one generation deeper than its
    deepest parent. Raises if a completion is not rational.
    """
    if len(disks) != 3:
        raise ValueError(f"Descartes generation requires exactly 3 disks, received {len(disks)}.")
    if not all(disk.is_disk for disk in disks):
        raise ValueError("Descartes generation currently supports only finite disks.")

    a, b, c = disks
    b1, b2, b3 = a.vector_beta, b.vector_beta, c.vector_beta
    beta_sum = b1 + b2 + b3
    beta_root = _sqrt(b1 * b2 + b2 * b3 + b3 * b1)

    # The same formula on the dotted centers, read as complex numbers.
    pair_re = Fraction(0)
    pair_im = Fraction(0)
    for p, q in ((a, b), (b, c), (c, a)):
        pair_re += p.x_dot * q.x_dot - p.y_dot * q.y_dot
        pair_im += p.x_dot * q.y_dot + p.y_dot * q.x_dot
    root_re, root_im = _complex_sqrt(pair_re, pair_im)
    sum_x = a.x_dot + b.x_dot + c.x_dot
    sum_y = a.y_dot + b.y_dot + c.y_dot

    depth = max(disk.depth or 0 for disk in disks) + 1
    found: dict[DiskKey, KocikDisk] = {}
    # This order fixes the order disks enter a packing; it matches the JavaScript library.
    for beta in (beta_sum + 2 * beta_root, beta_sum - 2 * beta_root):
        if beta == 0:
            continue
        for sign in (1, -1):
            candidate = KocikDisk(
                sum_x + sign * 2 * root_re, sum_y + sign * 2 * root_im, beta, depth=depth
            )
            if all(candidate.is_tangent_to(disk) for disk in disks):
                found.setdefault(candidate.key, candidate)
    return list(found.values())


def is_descartes_configuration(disks: Sequence[KocikDisk]) -> bool:
    """Whether three or four disks are all tangent to one another."""
    if not 3 <= len(disks) <= 4:
        raise ValueError("A Descartes configuration must consist of 3 or 4 disks.")
    return all(a.is_tangent_to(b) for a, b in combinations(disks, 2))
