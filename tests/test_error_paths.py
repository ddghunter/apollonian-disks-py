"""Error paths that the behavior tests do not reach."""

from fractions import Fraction

import pytest
from window import SEEDS

from apollonian_disks import (
    ApollonianPacking,
    KocikDisk,
    compute_descartes_candidates,
    format_rational,
)


def test_refuses_to_write_a_value_beyond_python_s_own_int_to_text_limit():
    with pytest.raises(ValueError, match="limit is 1024"):
        format_rational(Fraction(10**5000))


def test_refuses_a_completion_that_needs_the_root_of_a_negative_value():
    disks = [KocikDisk(0, 0, -1), KocikDisk(5, 0, -1), KocikDisk(0, 0, 1)]
    with pytest.raises(ValueError, match="negative value"):
        compute_descartes_candidates(disks)


def test_a_face_that_cannot_be_completed_stays_pending():
    # from_json trusts geometry, so it can hold a face of disks that are not
    # tangent and whose completion is irrational.
    state = {
        "version": 1,
        "disks": [{"xDot": x, "yDot": "0", "beta": "1"} for x in ("0", "2", "4")],
        "edges": [],
        "pendingFaces": [[0, 1, 2]],
        "deferredFaces": [],
        "processedFaces": None,
    }
    packing = ApollonianPacking.from_json(state)
    with pytest.raises(ValueError, match="no exact rational square root"):
        packing.generate(max_depth=1)
    assert packing.pending_faces == [(0, 1, 2)]
    assert packing.num_disks == 3


def saved_at_depth_two():
    packing = ApollonianPacking(SEEDS, track_processed_faces=True)
    packing.generate(max_depth=2)
    return packing.to_json()


def test_truncation_rejects_a_left_out_disk_with_a_malformed_parent_face():
    state = saved_at_depth_two()
    state["disks"][7]["parentFace"] = "x"
    with pytest.raises(ValueError, match="disk 7 has a `parentFace`"):
        ApollonianPacking.from_json(state, max_disks=5, truncate=True)


def test_truncation_keeps_malformed_records_for_the_structure_checks():
    state = saved_at_depth_two()
    state["pendingFaces"].append("x")
    with pytest.raises(ValueError, match="pending face"):
        ApollonianPacking.from_json(state, max_disks=5, truncate=True)


def test_verify_rejects_a_processed_face_that_is_not_a_tangent_triple():
    state = saved_at_depth_two()
    # Disks 3 and 4 are the top and bottom disks, which do not touch.
    state["processedFaces"].append([0, 3, 4, 5])
    ApollonianPacking.from_json(state)
    with pytest.raises(ValueError, match="not three mutually tangent"):
        ApollonianPacking.from_json(state, verify=True)


def test_true_is_not_the_number_one():
    state = ApollonianPacking(SEEDS).to_json()
    state["version"] = True
    with pytest.raises(ValueError, match="format version"):
        ApollonianPacking.from_json(state)
    with pytest.raises(ValueError, match="Orientation"):
        KocikDisk(0, 0, 1, orientation=True)


@pytest.mark.parametrize("center", [(0,), (0, 0, 0), 5, None])
def test_dilate_rejects_a_center_that_is_not_a_pair(center):
    with pytest.raises(ValueError, match="center"):
        KocikDisk(0, 0, 1).dilate(2, center)
    with pytest.raises(ValueError, match="center"):
        ApollonianPacking(SEEDS).dilate(2, center)
