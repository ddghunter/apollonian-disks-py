import math
from fractions import Fraction

import pytest
from window import LEFT, MAIN, TOP

from apollonian_disks import EuclideanDisk, KocikDisk


def test_stores_exact_fractions():
    disk = KocikDisk("1/3", 2, Fraction(5, 2))
    assert (disk.x_dot, disk.y_dot, disk.beta) == (Fraction(1, 3), 2, Fraction(5, 2))
    assert disk.orientation == 1
    assert disk.depth is None


def test_takes_orientation_from_the_sign_of_beta():
    assert MAIN.orientation == -1
    assert MAIN.is_outer
    assert not LEFT.is_outer
    with pytest.raises(ValueError, match="does not match the sign"):
        KocikDisk(0, 0, 2, orientation=-1)


def test_a_half_plane_needs_an_orientation():
    assert KocikDisk(0, 1, 0, orientation=-1).orientation == -1
    with pytest.raises(ValueError, match="half-planes"):
        KocikDisk(0, 1, 0)
    with pytest.raises(ValueError, match="half-planes"):
        KocikDisk(0, 1, 0, orientation=2)


@pytest.mark.parametrize("beta", [math.inf, -math.inf, "Infinity", None])
def test_an_infinite_beta_is_a_point(beta):
    point = KocikDisk(1, 2, beta)
    assert point.beta is None
    assert point.orientation == 1
    assert point.is_point


def test_rejects_a_nan_beta():
    with pytest.raises(ValueError, match="NaN"):
        KocikDisk(0, 0, math.nan)


@pytest.mark.parametrize(
    "args", [(0.5, 0, 1), (0, 2.0, 1), (0, 0, 1.5), (math.inf, 0, 1), (True, 0, 1)]
)
def test_rejects_inexact_coordinates(args):
    with pytest.raises(ValueError, match="not an exact input"):
        KocikDisk(*args)


@pytest.mark.parametrize("depth", [-1, 1.5, True, "2"])
def test_depth_must_be_a_non_negative_integer(depth):
    with pytest.raises(ValueError, match="depth"):
        KocikDisk(0, 0, 1, depth=depth)


def test_names_its_geometry():
    assert LEFT.geometry == "disk"
    assert KocikDisk(0, 1, 0, orientation=1).geometry == "half-plane"
    assert KocikDisk(0, 1, None).geometry == "point"
    assert LEFT.is_disk and not LEFT.is_half_plane and not LEFT.is_point


def test_gamma():
    assert LEFT.gamma == 0
    assert TOP.gamma == 1
    assert MAIN.gamma == 1
    assert KocikDisk(1, 2, None).gamma == 5
    assert KocikDisk(0, 1, 0, orientation=1).gamma == 2


def test_recovers_euclidean_center_and_signed_radius():
    assert (LEFT.x, LEFT.y, LEFT.r) == (Fraction(-1, 2), 0, Fraction(1, 2))
    assert MAIN.r == -1
    assert KocikDisk(0, 1, 0, orientation=1).r == math.inf
    assert KocikDisk(0, 1, 0, orientation=-1).r == -math.inf
    assert KocikDisk(3, 4, None).r == 0
    assert (KocikDisk(3, 4, None).x, KocikDisk(3, 4, None).y) == (3, 4)


def test_vectors():
    assert TOP.as_3_vector == (0, 2, 3)
    assert TOP.as_4_vector == (0, 2, 3, 1)
    assert TOP.as_st_vector == (0, 2, 1, 2)
    assert (TOP.z_dot, TOP.t_dot) == (1, 2)


def test_from_euclidean():
    assert KocikDisk.from_euclidean("-1/2", 0, "1/2") == LEFT
    assert KocikDisk.from_euclidean(0, 0, -1) == MAIN
    assert KocikDisk.from_euclidean(3, 4, 0) == KocikDisk(3, 4, None)
    assert KocikDisk.from_euclidean(0, 1, math.inf) == KocikDisk(0, 1, 0, orientation=1)
    assert KocikDisk.from_euclidean(0, 1, -math.inf) == KocikDisk(0, -1, 0, orientation=-1)
    assert KocikDisk.from_euclidean(0, 0, 1, depth=3).depth == 3
    with pytest.raises(ValueError, match="not an exact input"):
        KocikDisk.from_euclidean(0, 0, 0.5)


def test_to_euclidean():
    assert LEFT.to_euclidean() == EuclideanDisk(Fraction(-1, 2), Fraction(0), Fraction(1, 2), None)
    assert KocikDisk(0, 0, 1, depth=2).to_euclidean().depth == 2


def test_key_ignores_depth_and_equality_does_not():
    deeper = KocikDisk(0, 2, 3, depth=4)
    assert deeper.key == TOP.key
    assert deeper != TOP
    assert KocikDisk("2/4", 0, 1).key == KocikDisk("1/2", 0, 1).key
    assert KocikDisk(0, 1, None).key != KocikDisk(0, 1, 1).key
    assert KocikDisk(0, 1, 0, orientation=1).key != KocikDisk(0, 1, 0, orientation=-1).key


def test_is_immutable_and_hashable():
    with pytest.raises(AttributeError):
        LEFT.depth = 3  # type: ignore[misc]
    assert len({LEFT, KocikDisk(-1, 0, 2)}) == 1


def test_to_json_writes_exact_strings():
    assert KocikDisk("1/3", 0, "-5/2", depth=2).to_json() == {
        "xDot": "1/3",
        "yDot": "0",
        "beta": "-5/2",
        "depth": 2,
    }
    assert KocikDisk(1, 2, None).to_json() == {"xDot": "1", "yDot": "2", "beta": "Infinity"}
    assert KocikDisk(0, 1, 0, orientation=-1).to_json() == {
        "xDot": "0",
        "yDot": "1",
        "beta": "0",
        "orientation": -1,
    }


@pytest.mark.parametrize(
    "disk",
    [
        KocikDisk("1/3", 0, "-5/2", depth=2),
        KocikDisk(1, 2, None),
        KocikDisk(0, 1, 0, orientation=-1),
        KocikDisk(0, 0, 2**53 + 1),
    ],
)
def test_json_round_trip(disk):
    assert KocikDisk.from_json(disk.to_json()) == disk


@pytest.mark.parametrize(
    "value",
    [
        None,
        [],
        {"xDot": 0, "yDot": "0", "beta": "1"},
        {"xDot": "0", "yDot": "0"},
        {"xDot": "0", "yDot": "0", "beta": "1", "orientation": 2},
        {"xDot": "0", "yDot": "0", "beta": "1", "depth": -1},
        {"xDot": "0.5", "yDot": "0", "beta": "1"},
    ],
)
def test_from_json_rejects_malformed_input(value):
    with pytest.raises(ValueError):
        KocikDisk.from_json(value)
