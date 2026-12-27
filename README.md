# apollonian-disks

Exact Apollonian disk packings in Kocik's disk coordinates: generation,
transformation and inversion with rational arithmetic.

This is the Python port of
[apollonian-disks-js](https://github.com/ddghunter/apollonian-disks-js). Both
libraries generate the same packings in the same order and read each other's
JSON.

Every value is a `fractions.Fraction`. There is no floating point, so
tangency is decided exactly and a disk is never added twice.

## Install

The package is not on PyPI yet. For now, install it from GitHub:

```bash
pip install git+https://github.com/ddghunter/apollonian-disks-py
```

Python 3.11 or newer. No dependencies.

## Disks

A disk with center (x, y) and signed radius r is stored as `x_dot = x/r`,
`y_dot = y/r` and `beta = 1/r`. A negative radius is an outer disk: the
region outside the circle.

```python
from apollonian_disks import KocikDisk

left = KocikDisk.from_euclidean("-1/2", 0, "1/2")
right = KocikDisk.from_euclidean("1/2", 0, "1/2")

left.is_tangent_to(right)           # True
left.point_of_tangency_with(right)  # Point(x=Fraction(0, 1), y=Fraction(0, 1))
left.inner_product(right)           # Fraction(-1, 1)
```

Values are an `int`, a `Fraction` or a rational string such as `"-7/3"`.
Floats are refused, because `0.1` is not one tenth. The two exceptions carry
meaning: `math.inf` as `beta` is a point, and `±math.inf` as a radius is an
oriented half-plane.

The inner product decides how two disks meet: −1 tangent, 0 perpendicular.

Disks are immutable. `translate`, `dilate`, `invert` and `resize` return new
disks.

## Packings

```python
from apollonian_disks import ApollonianPacking, KocikDisk

seeds = [KocikDisk(0, 0, -1), KocikDisk(-1, 0, 2), KocikDisk(1, 0, 2)]
packing = ApollonianPacking(seeds)
packing.generate(max_curvature=50)

packing.num_disks
[disk.to_euclidean() for disk in packing.disks]
packing.edges  # pairs of indexes of tangent disks
```

Generation needs one limit, `max_depth` or `max_curvature`, given to the
constructor or to `generate`. Calling `generate` again with a higher limit
carries on from where it stopped.

`max_disks` (200 000 by default) caps the size. Reaching it raises
`ValueError` and leaves a valid packing; call `generate` with a higher
`max_disks` to continue.

`packing.dilate(factor, center)`, `packing.translate(dx, dy)` and
`packing.invert(circle)` transform every disk in place and keep the graph.
A `max_curvature` limit applies to disks as they are generated. A transform
changes the curvature of the disks already there and removes none, so
afterwards some may be beyond the limit.

Seeds must be finite disks that do not overlap, and each must belong to
three mutually tangent seeds. Coordinates must be rational, and so must
every disk generated from them; a completion that is not rational raises
`ValueError`.

## Saving

```python
import json

text = json.dumps(packing.to_json())
restored = ApollonianPacking.from_json(json.loads(text))
```

The format is the one apollonian-disks-js writes. Pass `verify=True` to
check the geometry of data you do not control.

A value is written as text of at most 1024 characters. Many transforms in a
row can produce a longer one; it stays usable in memory, and `to_json` then
raises `ValueError`.

## Not ported

The JavaScript library's worker job protocol and `generateBatch`.

## Development

```bash
uv sync
uv run pytest
uv run ruff check
uv run mypy --strict src
```

## License

MIT
