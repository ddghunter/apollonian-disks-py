"""Exact Kocik disks: circles, half-planes and points in rational coordinates."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Literal, NamedTuple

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


Scalar = int | Fraction | str
"""An exact input: an int, a Fraction, or a rational string such as "-7/3"."""
Orientation = Literal[1, -1]
Geometry = Literal["disk", "half-plane", "point"]
DiskKey = tuple[Fraction, Fraction, Fraction | str, int]


class Point(NamedTuple):
    x: Fraction
    y: Fraction


class EuclideanDisk(NamedTuple):
    """A disk by center and signed radius.

    A positive radius is an inner disk, a negative one an outer disk,
    ±math.inf an oriented half-plane and zero a point.
    """

    x: Fraction
    y: Fraction
    r: Fraction | float
    depth: int | None = None


@dataclass(frozen=True, slots=True, init=False)
class KocikDisk:
    """A disk, half-plane or point in Jerzy Kocik's coordinates.

    A disk with center (x, y) and signed radius r is stored as
    x_dot = x/r, y_dot = y/r and beta = 1/r. A half-plane has beta = 0 and an
    explicit orientation; a point has beta = None. With
    gamma = (x_dot² + y_dot² − 1) / beta, tangency and orthogonality become
    values of one inner product: −1 for tangent, 0 for perpendicular.
    """

    x_dot: Fraction
    y_dot: Fraction
    beta: Fraction | None
    orientation: Orientation
    depth: int | None

    def __init__(
        self,
        x_dot: Scalar,
        y_dot: Scalar,
        beta: Scalar | float | None,
        orientation: int | None = None,
        depth: int | None = None,
    ) -> None:
        store = object.__setattr__
        store(self, "x_dot", to_fraction(x_dot, "x_dot"))
        store(self, "y_dot", to_fraction(y_dot, "y_dot"))

        if depth is not None and (
            isinstance(depth, bool) or not isinstance(depth, int) or depth < 0
        ):
            raise ValueError("KocikDisk generation depth must be a non-negative integer.")
        store(self, "depth", depth)

        # NaN is malformed input, not the infinite curvature of a point.
        if isinstance(beta, float) and math.isnan(beta):
            raise ValueError("KocikDisk curvature (beta) must not be NaN.")
        if beta is None or beta == "Infinity" or (isinstance(beta, float) and math.isinf(beta)):
            store(self, "beta", None)
            store(self, "orientation", 1)
            return

        exact = to_fraction(beta, "beta")
        sign: Orientation
        if exact == 0:
            if isinstance(orientation, bool) or orientation not in (1, -1):
                raise ValueError("Orientation must be given as 1 or -1 for half-planes (beta = 0).")
            sign = 1 if orientation == 1 else -1
        else:
            sign = -1 if exact < 0 else 1
            if orientation is not None and orientation != sign:
                raise ValueError(
                    f"Orientation passed ({orientation}) does not match the sign of beta ({exact})."
                )
        store(self, "beta", exact)
        store(self, "orientation", sign)

    @classmethod
    def from_euclidean(
        cls, x: Scalar, y: Scalar, r: Scalar | float, depth: int | None = None
    ) -> KocikDisk:
        """Build a disk from a center and signed radius; see EuclideanDisk."""
        if isinstance(r, float) and math.isinf(r):
            sign = -1 if r < 0 else 1
            return cls(to_fraction(x, "x") * sign, to_fraction(y, "y") * sign, 0, sign, depth)
        radius = to_fraction(r, "r")
        if radius == 0:
            return cls(x, y, None, depth=depth)
        return cls(
            to_fraction(x, "x") / radius, to_fraction(y, "y") / radius, 1 / radius, depth=depth
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def is_point(self) -> bool:
        return self.beta is None

    @property
    def is_half_plane(self) -> bool:
        return self.beta == 0

    @property
    def is_disk(self) -> bool:
        return self.beta is not None and self.beta != 0

    @property
    def geometry(self) -> Geometry:
        if self.is_half_plane:
            return "half-plane"
        return "point" if self.is_point else "disk"

    @property
    def vector_beta(self) -> Fraction:
        """beta as a vector component: 1 for a point."""
        return Fraction(1) if self.beta is None else self.beta

    @property
    def effective_beta(self) -> Fraction:
        """The divisor that recovers Euclidean coordinates: 1 for points and half-planes."""
        return self.beta if self.beta else Fraction(1)

    @property
    def gamma(self) -> Fraction:
        """The co-curvature."""
        norm = self.x_dot * self.x_dot + self.y_dot * self.y_dot
        if self.beta is None:
            return norm
        if self.beta == 0:
            return norm * 2
        return (norm - 1) / self.beta

    @property
    def x(self) -> Fraction:
        return self.x_dot / self.effective_beta

    @property
    def y(self) -> Fraction:
        return self.y_dot / self.effective_beta

    @property
    def r(self) -> Fraction | float:
        """The signed radius: ±math.inf for a half-plane, 0 for a point."""
        if self.beta is None:
            return Fraction(0)
        if self.beta == 0:
            return math.inf * self.orientation
        return 1 / self.beta

    @property
    def is_outer(self) -> bool:
        return self.orientation < 0

    @property
    def z_dot(self) -> Fraction:
        return (self.vector_beta - self.gamma) / 2

    @property
    def t_dot(self) -> Fraction:
        return (self.vector_beta + self.gamma) / 2

    @property
    def as_3_vector(self) -> tuple[Fraction, Fraction, Fraction]:
        return (self.x_dot, self.y_dot, self.vector_beta)

    @property
    def as_4_vector(self) -> tuple[Fraction, Fraction, Fraction, Fraction]:
        return (self.x_dot, self.y_dot, self.vector_beta, self.gamma)

    @property
    def as_st_vector(self) -> tuple[Fraction, Fraction, Fraction, Fraction]:
        return (self.x_dot, self.y_dot, self.z_dot, self.t_dot)

    @property
    def key(self) -> DiskKey:
        """Identifies the geometry alone; two disks that differ only in depth share a key."""
        return (
            self.x_dot,
            self.y_dot,
            "point" if self.beta is None else self.beta,
            self.orientation,
        )

    # ------------------------------------------------------------------
    # Conversion
    # ------------------------------------------------------------------
    def to_euclidean(self) -> EuclideanDisk:
        return EuclideanDisk(self.x, self.y, self.r, self.depth)

    def to_json(self) -> dict[str, Any]:
        """Exact rational strings, in the format the JavaScript library reads and writes."""
        data: dict[str, Any] = {
            "xDot": format_rational(self.x_dot),
            "yDot": format_rational(self.y_dot),
            "beta": "Infinity" if self.beta is None else format_rational(self.beta),
        }
        if self.is_half_plane:
            data["orientation"] = self.orientation
        if self.depth is not None:
            data["depth"] = self.depth
        return data

    @classmethod
    def from_json(cls, value: object) -> KocikDisk:
        """Rebuild a disk from parsed JSON. Coordinates must be rational strings."""
        if not isinstance(value, dict):
            raise ValueError("A serialized KocikDisk must be an object.")
        for name in ("xDot", "yDot", "beta"):
            if not isinstance(value.get(name), str):
                raise ValueError(f"Serialized KocikDisk field `{name}` must be a rational string.")
        orientation = value.get("orientation")
        if orientation is not None and (
            isinstance(orientation, bool) or orientation not in (1, -1)
        ):
            raise ValueError("Serialized KocikDisk field `orientation` must be 1 or -1.")
        return cls(value["xDot"], value["yDot"], value["beta"], orientation, value.get("depth"))
