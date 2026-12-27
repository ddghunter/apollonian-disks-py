# Design

How the library behaves, in more detail than the [README](../README.md).

## Goals

- Exact Kocik disks, Apollonian packing generation under a limit, transforms
  of a whole packing, and saving to JSON.
- Every stored value is exact. An operation that cannot give an exact answer
  raises instead of approximating.
- Plain Python: 3.11 or newer, `fractions.Fraction`, no runtime dependencies.
  Every refused input raises `ValueError`.

Drawing, NumPy and SymPy support, and floating-point geometry are out of
scope.

## Layout

```
src/apollonian_disks/
  __init__.py   public names, __all__
  disks.py      KocikDisk, EuclideanDisk, Point, rational parsing
  packing.py    ApollonianPacking, Descartes helpers
  py.typed
tests/
  data/         packings from other programs
```

## Exact values

A scalar input is an `int`, a `Fraction` or a rational string. `bool` and
`float` are refused, with two exceptions that carry meaning:

- `math.inf` or the string `"Infinity"` as `beta` marks a point, as does
  `None`. NaN is an error.
- `math.inf` or `-math.inf` as a Euclidean radius marks an oriented
  half-plane.

`parse_rational(text)` accepts only `-?\d+(/\d+)?` with a nonzero
denominator, and refuses text longer than `MAX_RATIONAL_LENGTH` (1024)
before converting it. `Fraction(str)` alone is too permissive: it accepts
decimals, exponents, whitespace and underscores.

`format_rational(value)` writes lowest terms with the sign on the numerator
and no `/1`, and refuses output over the same limit.

## KocikDisk

A frozen dataclass with slots. Fields: `x_dot: Fraction`, `y_dot: Fraction`,
`beta: Fraction | None` (None for a point), `orientation: Literal[1, -1]`,
`depth: int | None`.

Construction: `KocikDisk(x_dot, y_dot, beta, orientation=None, depth=None)`.

- A nonzero beta fixes the orientation by its sign; a passed orientation
  that disagrees is an error.
- A zero beta (half-plane) requires an orientation of 1 or -1.
- A point has orientation 1.
- `depth` is a non-negative integer or None.
- `True` and `False` are not accepted as an orientation or a depth.

Members:

- Factory: `from_euclidean(x, y, r, depth=None)`.
- Properties: `gamma`, `effective_beta`, `vector_beta`, `x`, `y`, `r`
  (a `Fraction`, or ±`math.inf` for a half-plane), `is_outer`, `z_dot`,
  `t_dot`, `is_point`, `is_half_plane`, `is_disk`, `geometry`, `as_3_vector`,
  `as_4_vector`, `as_st_vector`, `key`.
- Conversion: `to_euclidean()` returning `EuclideanDisk(x, y, r, depth)`,
  `to_json()`, `from_json(value)`.
- Operations: `add`, `sub`, `inner_product`, `invert(circle)`,
  `dilate(factor, center=(0, 0))`, `resize(factor)`, `translate(dx, dy)`.
- Relations: `is_tangent_to`, `is_perpendicular_to`,
  `is_descartes_conjugate_of`, `point_of_tangency_with` (a `Point` or None).

`dilate` scales the plane about a center, so it preserves tangency when it is
applied to every disk; a negative factor adds a half-turn. `resize` changes
the curvature of one disk about its own center, and does not.

`invert` needs a finite disk as its circle, and ignores that circle's
orientation. An image that would be a half-plane raises.

Points and half-planes are experimental:

- A half-plane stores `x_dot` and `y_dot` multiplied by its orientation, as
  `from_euclidean` writes them. `x`, `y` and `translate` divide and multiply
  by the orientation, so translating by zero is the identity for either
  orientation.
- `invert` maps a point to the point at distance r²/d on the same ray from
  the center of the circle. The center itself has no image and is an error.
- `dilate` moves a point and raises for a half-plane.
- `resize` returns a point or a half-plane unchanged.
- A point is tangent to a disk when it lies on the disk's circle.

`key` is the tuple `(x_dot, y_dot, beta or "point", orientation)`. Equality
and hashing of a `KocikDisk` use the dataclass fields, so `depth` takes part.
A packing finds duplicates by `key`, which ignores depth.

## Descartes helpers

- `compute_descartes_candidates(disks)` takes three finite disks and returns
  the disks tangent to all three, with depth one more than the deepest
  parent. Candidates come in a fixed order: beta `sum + 2·root` before
  `sum − 2·root`, and within each, center `sum + 2·root` before
  `sum − 2·root`. A candidate with zero beta is skipped. A value with no exact
  rational square root is an error.
- `is_descartes_configuration(disks)` takes three or four disks and reports
  whether all pairs are tangent.

The complex arithmetic these need is private to `packing.py`.

## ApollonianPacking

`ApollonianPacking(initial_disks, *, max_curvature=None, max_depth=None,
max_disks=DEFAULT_MAX_DISKS, track_edges=True, track_processed_faces=False)`

`max_depth` is a positive integer. `max_curvature` is an exact value of at
least 1, compared with the absolute curvature. `max_disks` is a positive
integer or `math.inf`; `DEFAULT_MAX_DISKS` is 200 000.

Construction requires at least three seeds, at most one kind of limit, no more
seeds than `max_disks`, only finite disks, no two seeds overlapping, at least
one mutually tangent triple, and every seed in some triple. Edges are found
over all pairs and pending faces over all triples, in ascending index order.

Read-only state: `disks` (list of `KocikDisk`), `num_disks`, `edges`,
`pending_faces`, `deferred_faces`, `processed_faces`, `parent_faces` (per
disk, the face tuple it was generated from or None for a seed),
`track_edges`, `track_processed_faces`.

Methods:

- `has(disk)`: whether a disk with this key is present.
- `generate(*, max_curvature=None, max_depth=None, max_disks=None)`: works
  through the pending faces a batch at a time, breadth first. One kind of
  limit per packing, set by the constructor or the call. A candidate already
  present is skipped; one beyond the limit defers its face; a new one is
  appended with edges to its three parents, a processed-face record if
  tracked, and three new faces. Reaching `max_disks` raises `ValueError` after
  returning the unmerged faces to pending, so the packing stays valid and
  resumable. A call with a different limit returns deferred faces to pending
  first.
- `propose_disks_for_face(face)`: the candidates for one face, without adding
  them.
- `dilate(factor, center=(0, 0))`, `invert(circle)`, `translate(dx, dy)`:
  transform every disk in place. All images are computed before any is
  stored, so a failure changes nothing. `dilate` and `invert` forget the
  deferred limit; `translate` does not.
- `to_json()` and `from_json(state, *, verify=False, max_disks=None,
  truncate=False)`.

Faces are sorted index triples; edges are sorted pairs; both are stored in
insertion order without duplicates. The same seeds and limit give the same
disks, edges and faces in the same order.

## JSON format

The format has its own version number, currently 1, which does not follow the
version of this package.
[apollonian-disks-js](https://github.com/ddghunter/apollonian-disks-js) reads
and writes the same format, and that is the one thing the two libraries have
to agree on. A change that an existing reader could not load needs a new
version number.

A disk is an object with `xDot`, `yDot` and `beta` as rational strings
(`beta` is `"Infinity"` for a point), `orientation` only for a half-plane, and
`depth` only when set.

A packing is an object with:

- `version`: 1.
- `disks`: disk objects, each with `parentFace` as `"i:j:k"` when it was
  generated.
- `edges` and `processedFaces`: arrays of indexes, or null when not tracked.
- `pendingFaces` and `deferredFaces`: arrays of index triples.
- `deferredLimit`, `maxDepth`, `maxCurvature`: only when set.

`max_disks` is not saved, because it describes the computer doing the work.

`from_json` checks field types, exact coordinates, index ranges, duplicates
and self-loops. It refuses a packing with more than `max_disks` disks unless
`truncate` is set; then it loads the first disks and returns the faces of the
ones left out to pending. `verify` also checks that every edge and face is a
tangency and that every generated disk touches its parent face.

## Testing

pytest, written test-first.

1. Behavior tests for disks, transforms, Descartes completion, packing
   construction, limits, validation and serialization.
2. Reference packings: three CSV files from an independent program must equal
   the disks this library generates from the same seeds.
3. A JSON file written by apollonian-disks-js must load, and must save back
   unchanged. Generating that packing here must give the same file, which pins
   the order of disks, edges and faces.
