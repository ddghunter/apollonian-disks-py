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
            if orientation is not None and (isinstance(orientation, bool) or orientation != sign):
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
    def _position_divisor(self) -> Fraction:
        # x_dot = x * this. A half-plane stores its coordinates multiplied by
        # its orientation, as from_euclidean writes them.
        return Fraction(self.orientation) if self.beta == 0 else self.effective_beta

    @property
    def x(self) -> Fraction:
        return self.x_dot / self._position_divisor

    @property
    def y(self) -> Fraction:
        return self.y_dot / self._position_divisor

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

    # ------------------------------------------------------------------
    # Operations
    # ------------------------------------------------------------------
    def add(self, other: KocikDisk) -> KocikDisk:
        """Farey addition: componentwise on (x_dot, y_dot, beta). Not a geometric operation."""
        return KocikDisk(
            self.x_dot + other.x_dot,
            self.y_dot + other.y_dot,
            self.vector_beta + other.vector_beta,
        )

    def sub(self, other: KocikDisk) -> KocikDisk:
        return KocikDisk(
            self.x_dot - other.x_dot,
            self.y_dot - other.y_dot,
            self.vector_beta - other.vector_beta,
        )

    def inner_product(self, other: KocikDisk) -> Fraction:
        """⟨D1, D2⟩ = x1·x2 + y1·y2 − (β1·γ2 + γ1·β2)/2."""
        x1, y1, b1, g1 = self.as_4_vector
        x2, y2, b2, g2 = other.as_4_vector
        return x1 * x2 + y1 * y2 - (b1 * g2 + g1 * b2) / 2

    def translate(self, dx: Scalar, dy: Scalar) -> KocikDisk:
        """Move the disk by (dx, dy). Curvature does not change."""
        return KocikDisk(
            self.x_dot + to_fraction(dx, "dx") * self._position_divisor,
            self.y_dot + to_fraction(dy, "dy") * self._position_divisor,
            self.beta,
            self.orientation,
            self.depth,
        )

    def invert(self, circle: KocikDisk) -> KocikDisk:
        """The image of this disk under inversion in `circle`, which must be a finite disk."""
        if not circle.is_disk:
            raise ValueError("The inversion circle must be a finite disk.")
        # gamma and the dotted coordinates are measured from the center of
        # inversion, so move it to the origin first and move back at the end.
        shifted = self.translate(-circle.x, -circle.y)
        beta = shifted.gamma * circle.vector_beta**2
        if self.is_point:
            # A point at distance d from the center goes to distance r²/d on
            # the same ray; here beta is d²/r².
            if beta == 0:
                raise ValueError("The center of inversion has no image.")
            image = KocikDisk(shifted.x_dot / beta, shifted.y_dot / beta, None, depth=self.depth)
        elif beta == 0:
            raise ValueError(
                "Inversion resulted in a half-plane, but orientation handling "
                "is not implemented yet."
            )
        else:
            image = KocikDisk(shifted.x_dot, shifted.y_dot, beta, depth=self.depth)
        return image.translate(circle.x, circle.y)

    def dilate(self, factor: Scalar, center: tuple[Scalar, Scalar] = (0, 0)) -> KocikDisk:
        """The image of this disk when the plane is scaled by `factor` about `center`.

        Applied to every disk of a configuration this preserves tangency. A
        negative factor is a scaling combined with a half-turn. Half-planes are
        not supported. Compare `resize`, which changes one disk in place.
        """
        scale = to_fraction(factor, "factor")
        if scale == 0:
            raise ValueError("Dilation factor must not be zero.")
        if self.is_half_plane:
            raise ValueError("Dilation of a half-plane is not implemented yet.")
        try:
            x, y = center
        except (TypeError, ValueError):
            raise ValueError("Dilation center must be a pair (x, y).") from None
        cx, cy = to_fraction(x, "center x"), to_fraction(y, "center y")
        shifted = self.translate(-cx, -cy)
        if self.is_point:
            # A point has no radius; only its position scales.
            moved = KocikDisk(shifted.x_dot * scale, shifted.y_dot * scale, None, depth=self.depth)
        else:
            sign = -1 if scale < 0 else 1
            moved = KocikDisk(
                shifted.x_dot * sign,
                shifted.y_dot * sign,
                shifted.vector_beta / abs(scale),
                depth=self.depth,
            )
        return moved.translate(cx, cy)

    def resize(self, factor: Scalar) -> KocikDisk:
        """Multiply this one disk's curvature by `factor`, keeping its center.

        Not a scaling of the plane: it does not preserve tangency. Use `dilate`
        for that. A point or a half-plane has no curvature to change and is
        returned as it is.
        """
        scale = to_fraction(factor, "factor")
        if scale <= 0:
            raise ValueError("Resize factor must be positive.")
        if not self.is_disk:
            return self
        return KocikDisk(
            self.x_dot * scale, self.y_dot * scale, self.vector_beta * scale, depth=self.depth
        )

    # ------------------------------------------------------------------
    # Relations
    # ------------------------------------------------------------------
    def is_descartes_conjugate_of(self, other: KocikDisk) -> bool:
        return self.inner_product(other) == -7

    def is_perpendicular_to(self, other: KocikDisk) -> bool:
        return self.inner_product(other) == 0

    def is_tangent_to(self, other: KocikDisk) -> bool:
        # A point is tangent to a disk when it lies on its boundary, which is
        # an inner product of zero.
        if self.is_point or other.is_point:
            return self.is_perpendicular_to(other)
        return self.inner_product(other) == -1

    def point_of_tangency_with(self, other: KocikDisk) -> Point | None:
        if not self.is_tangent_to(other):
            return None
        if self.is_point:
            return Point(self.x, self.y)
        if other.is_point:
            return Point(other.x, other.y)
        total = self.add(other)
        return Point(total.x_dot / total.vector_beta, total.y_dot / total.vector_beta)
