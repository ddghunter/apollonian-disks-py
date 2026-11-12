import math
from itertools import combinations

import pytest
from window import BOTTOM, CONJUGATE, LEFT, MAIN, RIGHT, SEEDS, TOP

from apollonian_disks import DEFAULT_MAX_DISKS, ApollonianPacking, KocikDisk


def keys(packing):
    return [disk.key for disk in packing.disks]


def generated(**limit):
    packing = ApollonianPacking(SEEDS)
    packing.generate(**limit)
    return packing


def test_finds_edges_and_faces_among_the_seeds():
    packing = ApollonianPacking(SEEDS)
    assert packing.disks == SEEDS
    assert packing.num_disks == 3
    assert packing.edges == [(0, 1), (0, 2), (1, 2)]
    assert packing.pending_faces == [(0, 1, 2)]
    assert packing.parent_faces == [None, None, None]


def test_generates_the_first_layer():
    packing = generated(max_depth=1)
    assert keys(packing) == [d.key for d in [MAIN, LEFT, RIGHT, TOP, BOTTOM]]
    assert [d.depth for d in packing.disks] == [None, None, None, 1, 1]
    assert packing.parent_faces[3:] == [(0, 1, 2), (0, 1, 2)]
    assert len(packing.edges) == 9
    assert packing.pending_faces == []
    assert packing.deferred_faces == [
        (0, 1, 3),
        (0, 2, 3),
        (1, 2, 3),
        (0, 1, 4),
        (0, 2, 4),
        (1, 2, 4),
    ]


def test_generates_the_second_layer():
    packing = generated(max_depth=2)
    assert sorted(d.beta for d in packing.disks) == [-1, 2, 2, 3, 3, 6, 6, 6, 6, 15, 15]
    assert packing.has(CONJUGATE)


def test_edges_are_exactly_the_tangent_pairs():
    packing = generated(max_depth=3)
    tangent = [
        (i, j)
        for i, j in combinations(range(packing.num_disks), 2)
        if packing.disks[i].is_tangent_to(packing.disks[j])
    ]
    assert sorted(packing.edges) == tangent


def test_generation_needs_exactly_one_kind_of_limit():
    with pytest.raises(ValueError, match="requires either"):
        ApollonianPacking(SEEDS).generate()
    with pytest.raises(ValueError, match="Only one of"):
        ApollonianPacking(SEEDS, max_depth=2, max_curvature=10)
    with pytest.raises(ValueError, match="Only one of"):
        ApollonianPacking(SEEDS).generate(max_depth=2, max_curvature=10)
    with pytest.raises(ValueError, match="Only one of"):
        ApollonianPacking(SEEDS, max_depth=2).generate(max_curvature=10)
    with pytest.raises(ValueError, match="Only one of"):
        ApollonianPacking(SEEDS, max_curvature=10).generate(max_depth=2)


def test_uses_the_constructor_limit():
    packing = ApollonianPacking(SEEDS, max_depth=2)
    packing.generate()
    assert packing.num_disks == 11
    packing.generate(max_depth=2)
    assert packing.num_disks == 11


@pytest.mark.parametrize(
    "options",
    [
        {"max_depth": 0},
        {"max_depth": 1.5},
        {"max_depth": True},
        {"max_curvature": 0},
        {"max_curvature": "1/2"},
        {"max_curvature": 10.5},
        {"max_curvature": math.inf},
        {"max_disks": 0},
        {"max_disks": 2.5},
        {"max_disks": 2},
    ],
)
def test_rejects_invalid_limits(options):
    with pytest.raises(ValueError):
        ApollonianPacking(SEEDS, **options)


def test_an_invalid_per_call_limit_changes_nothing():
    packing = ApollonianPacking(SEEDS)
    with pytest.raises(ValueError, match="at least 1"):
        packing.generate(max_curvature=0)
    assert packing.pending_faces == [(0, 1, 2)]
    assert packing.num_disks == 3


def test_raising_the_depth_extends_a_finished_packing():
    packing = generated(max_depth=1)
    packing.generate(max_depth=2)
    assert keys(packing) == keys(generated(max_depth=2))


def test_a_curvature_limit_keeps_exactly_the_disks_within_it():
    packing = generated(max_curvature=15)
    deep = generated(max_depth=4)
    assert set(keys(packing)) == {d.key for d in deep.disks if abs(d.beta) <= 15}
    assert packing.pending_faces == []
    assert packing.deferred_faces != []


def test_changing_the_curvature_limit():
    packing = generated(max_curvature=15)
    count = packing.num_disks
    packing.generate(max_curvature=5)
    assert packing.num_disks == count
    packing.generate(max_curvature="61/2")
    assert set(keys(packing)) == set(keys(generated(max_curvature=30)))


def test_tracking_switches():
    plain = generated(max_depth=3)
    bare = ApollonianPacking(SEEDS, track_edges=False)
    bare.generate(max_depth=3)
    assert keys(bare) == keys(plain)
    assert bare.edges == [] and not bare.track_edges
    assert plain.processed_faces == [] and not plain.track_processed_faces

    tracked = ApollonianPacking(SEEDS, track_processed_faces=True)
    tracked.generate(max_depth=3)
    assert keys(tracked) == keys(plain)
    assert tracked.processed_faces[:2] == [(0, 1, 2, 3), (0, 1, 2, 4)]
    assert len(tracked.processed_faces) == tracked.num_disks - 3


def test_the_disk_ceiling_stops_generation_and_loses_no_work():
    assert DEFAULT_MAX_DISKS == 200_000
    packing = ApollonianPacking(SEEDS, max_depth=2, max_disks=7)
    with pytest.raises(ValueError, match="limit of 7 disks"):
        packing.generate()
    assert packing.num_disks == 7
    assert packing.pending_faces != []
    packing.generate(max_disks=math.inf)
    assert set(keys(packing)) == set(keys(generated(max_depth=2)))


def test_finishing_exactly_at_the_ceiling_is_not_an_error():
    packing = ApollonianPacking(SEEDS, max_depth=2, max_disks=11)
    packing.generate()
    assert packing.num_disks == 11


def test_seed_checks():
    with pytest.raises(ValueError, match="At least 3"):
        ApollonianPacking([MAIN, LEFT])
    with pytest.raises(ValueError, match="Seed disk 2 is a point"):
        ApollonianPacking([MAIN, LEFT, KocikDisk(0, 0, None)])
    with pytest.raises(ValueError, match="Seed disk 1 is not a KocikDisk"):
        ApollonianPacking([MAIN, {"xDot": 0}, RIGHT])
    with pytest.raises(ValueError, match="duplicate"):
        ApollonianPacking([MAIN, LEFT, LEFT])
    with pytest.raises(ValueError, match="no three mutually tangent"):
        ApollonianPacking([MAIN, LEFT, CONJUGATE])
    with pytest.raises(ValueError, match="Seed disk 3 is not part of any"):
        ApollonianPacking([MAIN, LEFT, RIGHT, KocikDisk.from_euclidean(0, "1/2", "1/10")])
    with pytest.raises(ValueError, match="Seed disks 1 and 3 overlap"):
        ApollonianPacking([MAIN, LEFT, RIGHT, KocikDisk.from_euclidean(0, 0, "1/4")])


def test_has():
    packing = generated(max_depth=1)
    assert packing.has(TOP)
    assert packing.has(KocikDisk(0, 2, 3, depth=9))
    assert not packing.has(CONJUGATE)


def test_propose_disks_for_face():
    packing = ApollonianPacking(SEEDS)
    assert [d.key for d in packing.propose_disks_for_face((2, 0, 1))] == [TOP.key, BOTTOM.key]
    assert packing.num_disks == 3
    for face in [(0, 1, 3), (0, 0, 1), (0, 1, -1), (0, 1)]:
        with pytest.raises(ValueError, match="not a valid face"):
            packing.propose_disks_for_face(face)


def test_returned_lists_are_copies():
    packing = ApollonianPacking(SEEDS)
    packing.disks.clear()
    packing.edges.clear()
    packing.pending_faces.clear()
    assert packing.num_disks == 3
    assert len(packing.edges) == 3
    assert packing.pending_faces == [(0, 1, 2)]


def test_a_packing_stopped_at_the_ceiling_can_be_saved_and_reloaded():
    # The first completion of the face is beyond the curvature limit and the
    # second meets the ceiling, so the face is put back; it must not also
    # stay deferred, or the saved state lists it twice.
    packing = ApollonianPacking([LEFT, RIGHT, TOP], max_curvature=10, max_disks=3)
    with pytest.raises(ValueError, match="max_disks"):
        packing.generate()
    assert packing.pending_faces == [(0, 1, 2)]
    assert packing.deferred_faces == []

    restored = ApollonianPacking.from_json(packing.to_json())
    restored.generate(max_disks=100)
    packing.generate(max_disks=100)
    assert restored.to_json() == packing.to_json()
    assert (0, 1, 2) in packing.deferred_faces


def test_a_curvature_limit_too_long_to_write_does_not_stop_generation():
    packing = ApollonianPacking(SEEDS, max_curvature=10**1024)
    with pytest.raises(ValueError, match="max_disks"):
        packing.generate(max_disks=5)
    assert packing.num_disks == 5
    with pytest.raises(ValueError, match="limit is 1024"):
        packing.to_json()
