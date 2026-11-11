"""Packings from other programs, compared exactly with what this library generates."""

import json
from fractions import Fraction
from pathlib import Path

import pytest
from window import SEEDS

from apollonian_disks import ApollonianPacking, KocikDisk

DATA = Path(__file__).parent / "data"
MAX_BEND = 999

# File, the denominator of every x*bend and y*bend in it, and how the other
# program was stopped.
REFERENCES = [
    ("2-2-3_packing.csv", 1, {"max_depth": 5}),
    ("11-14-15_packing.csv", 30, {"max_depth": 8}),
    ("18-23-27_packing.csv", 10, {"max_curvature": MAX_BEND}),
]


def exact(decimal, bend, denominator):
    # The file holds centers as decimals. With an integer bend, center * bend
    # is a rational with a known denominator, so the exact value is the
    # nearest multiple of 1/denominator.
    scaled = decimal * bend * denominator
    nearest = round(scaled)
    assert abs(scaled - nearest) < 1e-9
    return Fraction(nearest, denominator)


def read_reference(file, denominator):
    lines = (DATA / file).read_text().strip().split("\n")
    assert lines[0] == "bend, x, y"
    rows = []
    for line in lines[1:]:
        bend, x, y = line.split(",")
        rows.append(
            (
                exact(float(x), int(bend), denominator),
                exact(float(y), int(bend), denominator),
                int(bend),
            )
        )
    return rows


@pytest.mark.parametrize(("file", "denominator", "limit"), REFERENCES)
def test_matches_a_packing_from_an_independent_program(file, denominator, limit):
    rows = read_reference(file, denominator)
    assert len(set(rows)) == len(rows)

    # The other program counts generations from four seed disks.
    seeds = [KocikDisk(x_dot, y_dot, bend) for x_dot, y_dot, bend in rows[:4]]
    packing = ApollonianPacking(seeds, track_edges=False, **limit)
    packing.generate()

    generated = [(d.x_dot, d.y_dot, d.beta) for d in packing.disks if d.beta <= MAX_BEND]
    assert sorted(generated) == sorted(rows)


@pytest.fixture
def js_state():
    return json.loads((DATA / "window-max-curvature-50.json").read_text())


def test_reads_and_rewrites_a_packing_saved_by_the_javascript_library(js_state):
    assert ApollonianPacking.from_json(js_state, verify=True).to_json() == js_state


def test_generates_the_same_json_as_the_javascript_library(js_state):
    packing = ApollonianPacking(SEEDS, max_curvature=50, track_processed_faces=True)
    packing.generate()
    assert packing.to_json() == js_state
