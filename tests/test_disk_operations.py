import math
from fractions import Fraction
from itertools import combinations

import pytest
from window import BOTTOM, CONJUGATE, LEFT, MAIN, RIGHT, TOP

from apollonian_disks import KocikDisk, Point

WINDOW = [MAIN, LEFT, RIGHT, TOP, BOTTOM, CONJUGATE]
UNIT = KocikDisk(0, 0, 1)


def tangencies(disks):
    return [a.is_tangent_to(b) for a, b in combinations(disks, 2)]


def test_inner_product_values():
    assert MAIN.inner_product(MAIN) == 1
    assert MAIN.inner_product(LEFT) == -1
    assert LEFT.inner_product(RIGHT) == -1
    assert MAIN.inner_product(CONJUGATE) == -7


def test_relations():
    assert MAIN.is_tangent_to(TOP)
    assert CONJUGATE.is_tangent_to(TOP)
    assert not TOP.is_tangent_to(BOTTOM)
    assert MAIN.is_descartes_conjugate_of(CONJUGATE)
    # Circles of radius 3 and 4 with centers 5 apart cross at right angles.
    a = KocikDisk.from_euclidean(0, 0, 3)
    b = KocikDisk.from_euclidean(5, 0, 4)
    assert a.is_perpendicular_to(b)
    assert not a.is_tangent_to(b)


def test_a_point_on_a_circle_is_tangent_to_it():
    on = KocikDisk(1, 0, None)
    off = KocikDisk(2, 0, None)
    assert UNIT.is_tangent_to(on)
    assert on.is_tangent_to(UNIT)
    assert not UNIT.is_tangent_to(off)


def test_point_of_tangency():
    assert LEFT.point_of_tangency_with(RIGHT) == Point(Fraction(0), Fraction(0))
    assert MAIN.point_of_tangency_with(TOP) == Point(Fraction(0), Fraction(1))
    assert TOP.point_of_tangency_with(BOTTOM) is None
    assert UNIT.point_of_tangency_with(KocikDisk(1, 0, None)) == Point(Fraction(1), Fraction(0))
    assert KocikDisk(1, 0, None).point_of_tangency_with(UNIT) == Point(Fraction(1), Fraction(0))


def test_add_and_sub():
    assert LEFT.add(RIGHT) == KocikDisk(0, 0, 4)
    assert TOP.sub(LEFT) == KocikDisk(1, 2, 1)


def test_translate():
    assert LEFT.translate(1, "1/2") == KocikDisk.from_euclidean("1/2", "1/2", "1/2")
    assert KocikDisk(1, 2, None).translate(1, 1) == KocikDisk(2, 3, None)
    assert KocikDisk(0, 0, 1, depth=3).translate(1, 1).depth == 3
    assert tangencies([d.translate(3, -2) for d in WINDOW]) == tangencies(WINDOW)
    with pytest.raises(ValueError, match="not an exact input"):
        LEFT.translate(0.5, 0)


def test_dilate():
    assert LEFT.dilate(2) == KocikDisk.from_euclidean(-1, 0, 1)
    assert LEFT.dilate(2, (1, 0)) == KocikDisk.from_euclidean(-2, 0, 1)
    assert LEFT.dilate(-1) == RIGHT
    assert MAIN.dilate(3).r == -3
    assert LEFT.dilate(3).dilate("1/3") == LEFT
    assert KocikDisk(1, 2, None).dilate(3) == KocikDisk(3, 6, None)
    assert KocikDisk(0, 0, 1, depth=3).dilate(2).depth == 3
    assert tangencies([d.dilate("-5/3", (1, 2)) for d in WINDOW]) == tangencies(WINDOW)


def test_dilate_rejects_a_zero_factor_and_half_planes():
    with pytest.raises(ValueError, match="must not be zero"):
        LEFT.dilate(0)
    with pytest.raises(ValueError, match="half-plane"):
        KocikDisk(0, 1, 0, orientation=1).dilate(2)


def test_resize_keeps_the_center_and_divides_the_radius():
    resized = LEFT.resize(2)
    assert (resized.x, resized.y, resized.r) == (Fraction(-1, 2), 0, Fraction(1, 4))
    assert MAIN.resize(2).is_outer
    assert LEFT.resize(2).resize("1/2") == LEFT
    with pytest.raises(ValueError, match="positive"):
        LEFT.resize(0)


def test_invert():
    disk = KocikDisk.from_euclidean(2, 0, 1)
    image = disk.invert(UNIT)
    assert image == KocikDisk.from_euclidean("2/3", 0, "1/3")
    assert image.invert(UNIT) == disk
    assert KocikDisk(0, 3, 1, depth=2).invert(UNIT).depth == 2


def test_invert_preserves_tangency_and_adds_none():
    circle = KocikDisk.from_euclidean(3, 1, 2)
    assert tangencies([d.invert(circle) for d in WINDOW]) == tangencies(WINDOW)
    assert [d.invert(circle).invert(circle) for d in WINDOW] == WINDOW


def test_invert_refusals():
    with pytest.raises(ValueError, match="half-plane"):
        KocikDisk.from_euclidean(1, 0, 1).invert(UNIT)
    with pytest.raises(ValueError, match="finite disk"):
        LEFT.invert(KocikDisk(0, 0, None))


def test_invert_moves_a_point():
    assert KocikDisk(2, 0, None).invert(UNIT) == KocikDisk("1/2", 0, None)
    circle = KocikDisk.from_euclidean(3, 1, 2)
    point = KocikDisk(5, -2, None, depth=4)
    image = point.invert(circle)
    # The image is on the ray from the center, at distance r² / d.
    assert image == KocikDisk("47/13", "1/13", None, depth=4)
    assert image.invert(circle) == point
    # A point on the circle stays where it is.
    assert KocikDisk(0, 1, None).invert(UNIT) == KocikDisk(0, 1, None)
    with pytest.raises(ValueError, match="center of inversion"):
        KocikDisk(3, 1, None).invert(circle)


def test_inverting_a_point_on_a_disk_keeps_it_on_the_image():
    circle = KocikDisk.from_euclidean(3, 1, 2)
    for a, b in combinations(WINDOW, 2):
        if a.is_tangent_to(b):
            x, y = a.point_of_tangency_with(b)
            image = KocikDisk(x, y, None).invert(circle)
            assert image.is_tangent_to(a.invert(circle))
            assert image.is_tangent_to(b.invert(circle))


@pytest.mark.parametrize("r", [math.inf, -math.inf])
def test_translate_moves_a_half_plane_of_either_orientation(r):
    half_plane = KocikDisk.from_euclidean(2, 3, r)
    assert (half_plane.x, half_plane.y, half_plane.r) == (2, 3, r)
    assert half_plane.translate(0, 0) == half_plane
    moved = half_plane.translate(5, -2)
    assert (moved.x, moved.y, moved.r) == (7, 1, r)
    assert moved.translate(-5, 2) == half_plane
    assert half_plane.translate(1, 1).translate(4, -3) == moved


def test_resize_leaves_points_and_half_planes_where_they_are():
    point = KocikDisk(2, 0, None, depth=1)
    half_plane = KocikDisk(2, 3, 0, orientation=-1)
    assert point.resize(3) == point
    assert half_plane.resize(3) == half_plane
    with pytest.raises(ValueError, match="positive"):
        point.resize(0)
