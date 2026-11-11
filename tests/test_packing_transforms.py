import pytest
from window import LEFT, SEEDS

from apollonian_disks import ApollonianPacking, KocikDisk

CIRCLE = KocikDisk.from_euclidean(3, 1, 2)


def packing(depth=2):
    result = ApollonianPacking(SEEDS)
    result.generate(max_depth=depth)
    return result


def key_set(p):
    return {disk.key for disk in p.disks}


def all_edges_tangent(p):
    return all(p.disks[i].is_tangent_to(p.disks[j]) for i, j in p.edges)


def test_dilate_scales_every_disk_and_leaves_the_graph():
    p = packing()
    before, edges, parents = p.disks, p.edges, p.parent_faces
    p.dilate(2, (1, "1/2"))
    assert p.disks == [disk.dilate(2, (1, "1/2")) for disk in before]
    assert (p.edges, p.parent_faces) == (edges, parents)
    assert all_edges_tangent(p)
    assert p.has(LEFT.dilate(2, (1, "1/2")))
    assert not p.has(LEFT)


def test_dilate_before_or_after_generation_gives_the_same_packing():
    after = packing()
    after.dilate("-3/2")
    before = ApollonianPacking([disk.dilate("-3/2") for disk in SEEDS])
    before.generate(max_depth=2)
    assert key_set(after) == key_set(before)


def test_dilate_is_undone_by_the_reciprocal():
    p = packing()
    before = p.disks
    p.dilate(3)
    p.dilate("1/3")
    assert p.disks == before


def test_max_curvature_stays_absolute_after_scaling_up():
    p = ApollonianPacking(SEEDS, max_curvature=15)
    p.generate()
    count = p.num_disks
    p.dilate(2)
    p.generate()
    assert p.num_disks > count
    assert all(abs(disk.beta) <= 15 for disk in p.disks)


def test_dilate_rejects_a_bad_factor_and_changes_nothing():
    p = packing()
    before = p.disks
    for factor in (0, 0.5):
        with pytest.raises(ValueError):
            p.dilate(factor)
    assert p.disks == before
    assert p.has(LEFT)


def test_translate_moves_every_disk_and_keeps_deferred_faces():
    p = packing()
    before, deferred = p.disks, p.deferred_faces
    p.translate(5, "-1/3")
    assert p.disks == [disk.translate(5, "-1/3") for disk in before]
    assert all_edges_tangent(p)
    p.generate(max_depth=2)
    assert p.num_disks == len(before)
    assert p.deferred_faces == deferred


def test_invert_maps_every_disk_and_leaves_the_graph():
    p = packing()
    before, edges = p.disks, p.edges
    p.invert(CIRCLE)
    assert p.disks == [disk.invert(CIRCLE) for disk in before]
    assert p.edges == edges
    assert all_edges_tangent(p)
    p.invert(CIRCLE)
    assert p.disks == before


def test_invert_before_or_after_generation_gives_the_same_packing():
    after = packing()
    after.invert(CIRCLE)
    before = ApollonianPacking([disk.invert(CIRCLE) for disk in SEEDS])
    before.generate(max_depth=2)
    assert key_set(after) == key_set(before)


def test_invert_reexamines_deferred_faces_under_a_curvature_limit():
    p = ApollonianPacking(SEEDS, max_curvature=15)
    p.generate()
    assert p.pending_faces == []
    p.invert(CIRCLE)
    count = p.num_disks
    p.generate()
    # Inversion changed the curvature of the disks already present, so some of
    # those may now be beyond the limit; only new disks are held to it.
    assert all(abs(disk.beta) <= 15 for disk in p.disks[count:])
    assert p.pending_faces == []
    assert all_edges_tangent(p)


def test_invert_refuses_and_changes_nothing():
    p = packing()
    before = p.disks
    # The outer circle passes through (1, 0), so its image would be a half-plane.
    with pytest.raises(ValueError, match="half-plane"):
        p.invert(KocikDisk.from_euclidean(1, 0, 1))
    with pytest.raises(ValueError, match="finite disk"):
        p.invert(KocikDisk(0, 0, None))
    assert p.disks == before
    assert p.has(LEFT)
