import pytest
from window import BOTTOM, CONJUGATE, LEFT, MAIN, RIGHT, SEEDS, TOP

from apollonian_disks import KocikDisk, compute_descartes_candidates, is_descartes_configuration


def test_returns_both_completions_in_a_fixed_order():
    candidates = compute_descartes_candidates(SEEDS)
    assert [c.key for c in candidates] == [TOP.key, BOTTOM.key]
    assert [c.depth for c in candidates] == [1, 1]


def test_depth_is_one_more_than_the_deepest_parent():
    parents = [KocikDisk(0, 0, -1, depth=1), KocikDisk(-1, 0, 2), KocikDisk(1, 0, 2, depth=3)]
    assert {c.depth for c in compute_descartes_candidates(parents)} == {4}


def test_includes_the_parent_face_s_other_neighbor():
    keys = [c.key for c in compute_descartes_candidates([LEFT, RIGHT, TOP])]
    assert sorted(keys, key=str) == sorted([MAIN.key, CONJUGATE.key], key=str)


def test_skips_the_zero_curvature_completion():
    # Two unit circles resting on the line y = 0 with a small circle between
    # them: one completion is the line itself, which is not a finite disk.
    disks = [
        KocikDisk.from_euclidean(-1, 1, 1),
        KocikDisk.from_euclidean(1, 1, 1),
        KocikDisk.from_euclidean(0, "1/4", "1/4"),
    ]
    assert compute_descartes_candidates(disks) == [KocikDisk(0, 7, 12, depth=1)]


def test_requires_exactly_three_finite_disks():
    with pytest.raises(ValueError, match="exactly 3 disks"):
        compute_descartes_candidates([MAIN, LEFT])
    with pytest.raises(ValueError, match="only finite disks"):
        compute_descartes_candidates([MAIN, LEFT, KocikDisk(0, 0, None)])


def test_refuses_an_irrational_completion():
    disks = [KocikDisk(0, 0, 1), KocikDisk(2, 0, 1), KocikDisk(4, 0, 1)]
    with pytest.raises(ValueError, match="no exact rational square root"):
        compute_descartes_candidates(disks)


def test_is_descartes_configuration():
    assert is_descartes_configuration([MAIN, LEFT, RIGHT, TOP])
    assert is_descartes_configuration([MAIN, LEFT, RIGHT])
    assert not is_descartes_configuration([MAIN, LEFT, RIGHT, CONJUGATE])
    assert not is_descartes_configuration([MAIN, TOP, BOTTOM])
    with pytest.raises(ValueError, match="3 or 4 disks"):
        is_descartes_configuration([MAIN, LEFT])
    with pytest.raises(ValueError, match="3 or 4 disks"):
        is_descartes_configuration([MAIN, LEFT, RIGHT, TOP, BOTTOM])
