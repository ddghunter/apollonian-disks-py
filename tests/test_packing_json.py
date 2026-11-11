import copy
import json

import pytest
from window import SEEDS

from apollonian_disks import ApollonianPacking


def saved(depth=1, **options):
    packing = ApollonianPacking(SEEDS, **options)
    packing.generate(max_depth=depth)
    return packing


def test_to_json_shape():
    state = saved().to_json()
    assert state == {
        "version": 1,
        "disks": [
            {"xDot": "0", "yDot": "0", "beta": "-1"},
            {"xDot": "-1", "yDot": "0", "beta": "2"},
            {"xDot": "1", "yDot": "0", "beta": "2"},
            {"xDot": "0", "yDot": "2", "beta": "3", "depth": 1, "parentFace": "0:1:2"},
            {"xDot": "0", "yDot": "-2", "beta": "3", "depth": 1, "parentFace": "0:1:2"},
        ],
        "edges": [[0, 1], [0, 2], [1, 2], [0, 3], [1, 3], [2, 3], [0, 4], [1, 4], [2, 4]],
        "pendingFaces": [],
        "deferredFaces": [[0, 1, 3], [0, 2, 3], [1, 2, 3], [0, 1, 4], [0, 2, 4], [1, 2, 4]],
        "deferredLimit": "maxDepth:1",
        "processedFaces": None,
    }
    assert json.loads(json.dumps(state)) == state


def test_restores_an_identical_state():
    packing = saved(depth=3, track_processed_faces=True)
    state = packing.to_json()
    restored = ApollonianPacking.from_json(json.loads(json.dumps(state)))
    assert restored.to_json() == state
    assert restored.disks == packing.disks
    assert restored.parent_faces == packing.parent_faces
    assert restored.processed_faces == packing.processed_faces


def test_keeps_tracking_switched_off():
    state = saved(track_edges=False).to_json()
    assert state["edges"] is None and state["processedFaces"] is None
    restored = ApollonianPacking.from_json(state)
    assert not restored.track_edges and not restored.track_processed_faces


def test_keeps_the_configured_limit():
    by_curvature = ApollonianPacking(SEEDS, max_curvature="31/2")
    by_curvature.generate()
    state = by_curvature.to_json()
    assert state["maxCurvature"] == "31/2"
    assert state["deferredLimit"] == "maxCurvature:31/2"
    assert "maxDepth" not in state
    assert ApollonianPacking.from_json(state).to_json() == state

    by_depth = ApollonianPacking(SEEDS, max_depth=2)
    assert by_depth.to_json()["maxDepth"] == 2
    assert "deferredLimit" not in by_depth.to_json()


def test_generation_carries_on_from_a_restored_packing():
    restored = ApollonianPacking.from_json(saved(depth=1).to_json())
    restored.generate(max_depth=3)
    assert [d.key for d in restored.disks] == [d.key for d in saved(depth=3).disks]


def set_field(name, value):
    return lambda state: state.update({name: value})


@pytest.mark.parametrize(
    "damage",
    [
        set_field("version", 2),
        set_field("disks", "x"),
        set_field("edges", "x"),
        set_field("pendingFaces", None),
        set_field("maxDepth", "2"),
        set_field("maxCurvature", 15),
        set_field("deferredLimit", 3),
        lambda s: s["edges"].append([0, 99]),
        lambda s: s["edges"].append([0, 1]),
        lambda s: s["edges"].append([1, 1]),
        lambda s: s["edges"].append([0, 1, 2]),
        lambda s: s["edges"].append([0, True]),
        lambda s: s["pendingFaces"].extend([[0, 1, 3], [3, 1, 0]]),
        lambda s: s["pendingFaces"].append([0, 0, 1]),
        lambda s: s["pendingFaces"].append([0, 1, 3.0]),
        lambda s: s["deferredFaces"].append(s["deferredFaces"][0]),
        lambda s: s["disks"][0].update(xDot=0),
        lambda s: s["disks"][3].update(parentFace=7),
        lambda s: s["disks"][3].update(parentFace="0:1"),
        lambda s: s["disks"].append(dict(s["disks"][0])),
        lambda s: s["disks"].append({"xDot": "0", "yDot": "0", "beta": "Infinity"}),
    ],
)
def test_rejects_malformed_state(damage):
    state = saved().to_json()
    damage(state)
    with pytest.raises(ValueError):
        ApollonianPacking.from_json(state)


def test_rejects_state_that_is_not_an_object():
    with pytest.raises(ValueError, match="must be an object"):
        ApollonianPacking.from_json([])


def test_rejects_a_processed_face_duplicate():
    state = saved(track_processed_faces=True).to_json()
    state["processedFaces"].append([2, 1, 0, 3])
    with pytest.raises(ValueError, match="duplicate"):
        ApollonianPacking.from_json(state)


def test_verify_checks_the_geometry():
    good = saved(depth=2, track_processed_faces=True).to_json()
    assert ApollonianPacking.from_json(good, verify=True).to_json() == good

    damaged = [
        lambda s: s["edges"].append([3, 4]),
        lambda s: s["pendingFaces"].append([0, 3, 4]),
        lambda s: s["processedFaces"].append([0, 1, 2, 5]),
        lambda s: s["disks"][5].update(parentFace="0:1:4"),
        lambda s: s["disks"][5].update(parentFace="0:1:99"),
    ]
    for damage in damaged:
        state = copy.deepcopy(good)
        damage(state)
        # The structure is still sound, so only verify refuses it.
        ApollonianPacking.from_json(state)
        with pytest.raises(ValueError):
            ApollonianPacking.from_json(state, verify=True)


def test_a_packing_over_the_ceiling_is_refused_unless_truncated():
    original = ApollonianPacking(SEEDS, max_depth=2)
    original.generate()
    state = original.to_json()
    with pytest.raises(ValueError, match="more than the limit of 5"):
        ApollonianPacking.from_json(state, max_disks=5)

    cut = ApollonianPacking.from_json(state, max_disks=5, truncate=True)
    assert cut.disks == original.disks[:5]
    assert len(cut.pending_faces) == 6
    assert all(max(edge) < 5 for edge in cut.edges)
    cut.generate(max_disks=11)
    assert {d.key for d in cut.disks} == {d.key for d in original.disks}


def test_truncating_within_the_ceiling_changes_nothing():
    state = saved(depth=2).to_json()
    assert ApollonianPacking.from_json(state, max_disks=11, truncate=True).to_json() == state


def test_truncation_will_not_cut_into_the_seeds():
    state = saved(depth=2).to_json()
    with pytest.raises(ValueError, match="seed disk"):
        ApollonianPacking.from_json(state, max_disks=2, truncate=True)
