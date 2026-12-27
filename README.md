# Apollonian Disks Py

<p align="center">
  <img src="assets/packing.svg" width="380" alt="An Apollonian packing: a large circle filled with tangent disks, the largest labeled with their curvatures 11, 14, 15, 23, 26 and 35">
</p>

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#contributing)

Explore Apollonian disk packings in Python, with a `Fraction` for every
coordinate and nothing to install but the package itself. The disks use the
coordinates introduced by Jerzy Kocik.

**Working in JavaScript or TypeScript?** Use the sister library,
[apollonian-disks-js](https://github.com/ddghunter/apollonian-disks-js). The two
can open each other's saved packings.

## Quick Start

The package is not on PyPI yet. Install it from GitHub, with Python 3.11 or
newer:

```bash
pip install git+https://github.com/ddghunter/apollonian-disks-py
```

Three circles that touch each other are enough to fill the rest:

```python
from apollonian_disks import ApollonianPacking, KocikDisk

seeds = [
    KocikDisk.from_euclidean(0, 0, -1),  # the outer circle
    KocikDisk.from_euclidean("-1/2", 0, "1/2"),
    KocikDisk.from_euclidean("1/2", 0, "1/2"),
]
packing = ApollonianPacking(seeds)
packing.generate(max_curvature=50)

packing.num_disks  # 69
sorted({int(disk.beta) for disk in packing.disks})
# [-1, 2, 3, 6, 11, 14, 15, 18, ...]
```

Those are the curvatures, 1/r, and each one is a whole number. The packing in
the picture starts from −6, 11, 14 and 15 instead, and its curvatures are
whole numbers too.

## Draw It

The library leaves drawing to you. An SVG takes a few lines:

```python
from pathlib import Path

circles = "".join(
    f'<circle cx="{float(d.x)}" cy="{float(-d.y)}" r="{abs(float(d.r))}"/>'
    for d in packing.disks
)
Path("packing.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1.01 -1.01 2.02 2.02" '
    f'fill="none" stroke="black" stroke-width="0.004">{circles}</svg>'
)
```

Open `packing.svg` in a browser. The conversion to `float` happens here, for
the picture; the packing stays exact.

## Disks

A disk with center (x, y) and signed radius r is stored as `x_dot = x/r`,
`y_dot = y/r` and `beta = 1/r`. A negative radius is an outer disk: the
region outside the circle.

```python
_, left, right = seeds

left.is_tangent_to(right)           # True
left.point_of_tangency_with(right)  # Point(x=Fraction(0, 1), y=Fraction(0, 1))
left.inner_product(right)           # Fraction(-1, 1)
```

The inner product decides how two disks meet: −1 tangent, 0 perpendicular.

Values are an `int`, a `Fraction` or a rational string such as `"-7/3"`.
Floats are refused, because `0.1` is not one tenth. The two exceptions carry
meaning: `math.inf` as `beta` is a point, and `±math.inf` as a radius is an
oriented half-plane.

Disks are immutable. `translate`, `dilate`, `invert` and `resize` return new
disks.

## Packings

**Limits.** Generation needs one limit, `max_depth` or `max_curvature`, given
to the constructor or to `generate`. Call `generate` again with a higher limit
to carry on from where it stopped. `max_disks` (200 000 by default) caps the
size. Reaching it raises `ValueError` and leaves a valid packing; call
`generate` with a higher `max_disks` to continue.

**Tangencies.** `packing.edges` lists the pairs of disks that touch, by index,
ready for a graph library.

**Transforms.** `packing.dilate(factor, center)`, `packing.translate(dx, dy)`
and `packing.invert(circle)` move every disk in place and keep the graph. A
`max_curvature` limit applies to disks as they are generated. A transform
changes the curvature of the disks already there and removes none, so
afterwards some may be beyond the limit.

**Seeds.** Seeds must be finite disks that do not overlap, and each must
belong to three mutually tangent seeds. Coordinates must be rational, and so
must every disk generated from them; a completion that is not rational raises
`ValueError`.

## Saving

```python
import json

text = json.dumps(packing.to_json())
restored = ApollonianPacking.from_json(json.loads(text))
```

You can load this file in the JavaScript library, and load its files here.
Pass `verify=True` to check the geometry of data you do not control.

A value is written as text of at most 1024 characters. Many transforms in a
row can produce a longer one; it stays usable in memory, and `to_json` then
raises `ValueError`.

## Sister Libraries

| | Python (this one) | [JS](https://github.com/ddghunter/apollonian-disks-js) |
| --- | --- | --- |
| Runs on | Python 3.11+ | Node 20+ |
| A packing's disks | `KocikDisk` objects | Plain records of exact strings |
| Generate in batches or in a worker | No | Yes |
| Dependencies | None | `fraction.js` |
| Saved packings | Same JSON | Same JSON |

Each library has its own API and version number. They share the JSON format.

The project began with Jerzy Kocik's request for an interactive disk
dashboard. The JavaScript library
[tells that story](https://github.com/ddghunter/apollonian-disks-js#origin),
and its [guide](https://github.com/ddghunter/apollonian-disks-js/blob/main/docs/guide.md)
explains the ideas behind both.

## Stable & Experimental

This is version 0.1.0. Names and behavior may change before 1.0.

- **Stable:** disks with a finite, nonzero radius, including an outer disk
  with a negative radius, and everything a packing does with them.
- **Experimental:** points and half-planes. `KocikDisk` can represent both,
  but neither can seed a packing, and an inversion or dilation whose result
  would be a half-plane raises `ValueError`.
- **Skipped without an error:** straight lines. If a shape touching three disks
  would be a line, as for curvatures 1, 1 and 4, `generate()` leaves it out.

## Contributing

Pull requests are welcome, whether you bring math, code, a clearer
explanation or a picture. A failing test or a small example is a good first
one. If your change affects the saved JSON, say so, because the JavaScript
library reads it too. [Design](docs/design.md) describes how each part behaves.

## Development

Install [uv](https://docs.astral.sh/uv/), then run these before you open a pull
request:

```bash
uv sync
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy --strict src
```

## License

[MIT](LICENSE)
