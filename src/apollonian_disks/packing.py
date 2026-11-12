"""Apollonian packings: Descartes completion and the packing graph."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Sequence
from fractions import Fraction
from itertools import combinations
from typing import Any

from .disks import DiskKey, KocikDisk, Scalar, format_rational, to_fraction


def _sqrt(value: Fraction) -> Fraction:
    if value < 0:
        raise ValueError(f"Cannot take the square root of the negative value {value}.")
    numerator = math.isqrt(value.numerator)
    denominator = math.isqrt(value.denominator)
    if numerator**2 != value.numerator or denominator**2 != value.denominator:
        # No floating-point fallback: an approximate root would be rejected
        # later by the exact tangency checks, silently dropping geometry.
        raise ValueError(
            f"{value} has no exact rational square root; irrational values are not supported."
        )
    return Fraction(numerator, denominator)


def _complex_sqrt(re: Fraction, im: Fraction) -> tuple[Fraction, Fraction]:
    if im == 0:
        return (_sqrt(re), Fraction(0)) if re >= 0 else (Fraction(0), _sqrt(-re))
    modulus = _sqrt(re * re + im * im)
    root_im = _sqrt((modulus - re) / 2)
    return _sqrt((modulus + re) / 2), -root_im if im < 0 else root_im


def compute_descartes_candidates(disks: Sequence[KocikDisk]) -> list[KocikDisk]:
    """The disks tangent to all three given disks, by the complex Descartes theorem.

    Returns none, one or two disks, each one generation deeper than its
    deepest parent. Raises if a completion is not rational.
    """
    if len(disks) != 3:
        raise ValueError(f"Descartes generation requires exactly 3 disks, received {len(disks)}.")
    if not all(disk.is_disk for disk in disks):
        raise ValueError("Descartes generation currently supports only finite disks.")

    a, b, c = disks
    b1, b2, b3 = a.vector_beta, b.vector_beta, c.vector_beta
    beta_sum = b1 + b2 + b3
    beta_root = _sqrt(b1 * b2 + b2 * b3 + b3 * b1)

    # The same formula on the dotted centers, read as complex numbers.
    pair_re = Fraction(0)
    pair_im = Fraction(0)
    for p, q in ((a, b), (b, c), (c, a)):
        pair_re += p.x_dot * q.x_dot - p.y_dot * q.y_dot
        pair_im += p.x_dot * q.y_dot + p.y_dot * q.x_dot
    root_re, root_im = _complex_sqrt(pair_re, pair_im)
    sum_x = a.x_dot + b.x_dot + c.x_dot
    sum_y = a.y_dot + b.y_dot + c.y_dot

    depth = max(disk.depth or 0 for disk in disks) + 1
    found: dict[DiskKey, KocikDisk] = {}
    # This order fixes the order disks enter a packing; it matches the JavaScript library.
    for beta in (beta_sum + 2 * beta_root, beta_sum - 2 * beta_root):
        if beta == 0:
            continue
        for sign in (1, -1):
            candidate = KocikDisk(
                sum_x + sign * 2 * root_re, sum_y + sign * 2 * root_im, beta, depth=depth
            )
            if all(candidate.is_tangent_to(disk) for disk in disks):
                found.setdefault(candidate.key, candidate)
    return list(found.values())


def is_descartes_configuration(disks: Sequence[KocikDisk]) -> bool:
    """Whether three or four disks are all tangent to one another."""
    if not 3 <= len(disks) <= 4:
        raise ValueError("A Descartes configuration must consist of 3 or 4 disks.")
    return all(a.is_tangent_to(b) for a, b in combinations(disks, 2))


Edge = tuple[int, int]
Face = tuple[int, int, int]
ProcessedFace = tuple[int, int, int, int]

DEFAULT_MAX_DISKS = 200_000
"""The ceiling on disk count when a packing is not given one."""


def _is_index(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


_PARENT_FACE = re.compile(r"[0-9]+:[0-9]+:[0-9]+")


def _parse_parent_face(text: object) -> Face | None:
    if not isinstance(text, str) or _PARENT_FACE.fullmatch(text) is None:
        return None
    i, j, k = (int(part) for part in text.split(":"))
    return (i, j, k)


def _check_max_disks(max_disks: object) -> None:
    if max_disks != math.inf and not (_is_index(max_disks) and max_disks != 0):
        raise ValueError("`max_disks` must be a positive integer or math.inf.")


def _check_max_depth(max_depth: object) -> None:
    if not _is_index(max_depth) or max_depth == 0:
        raise ValueError("`max_depth` must be a positive integer.")


def _resolve_max_curvature(value: object) -> Fraction:
    message = "`max_curvature` must be an int, Fraction or rational string that is at least 1."
    try:
        max_curvature = to_fraction(value, "max_curvature")
    except ValueError as error:
        raise ValueError(f"{message} {error}") from None
    if max_curvature < 1:
        raise ValueError(message)
    return max_curvature


class ApollonianPacking:
    """An Apollonian packing grown from seed disks, as a graph of tangencies.

    Disks are indexed in the order they were added. An edge is a pair of
    tangent disks; a face is three mutually tangent disks, which generation
    completes with the disks tangent to all three.
    """

    _disks: list[KocikDisk]
    _keys: set[DiskKey]
    _parent_faces: list[Face | None]
    _edges: dict[Edge, None] | None
    _pending: dict[Face, None]
    # Faces whose next disk was beyond the limit in force when they were
    # processed. Set aside, not requeued, so generation under one limit
    # finishes; a call with a different limit brings them back.
    _deferred: dict[Face, None]
    _processed: dict[ProcessedFace, None] | None
    _deferred_limit: str | None
    _max_curvature: Fraction | None
    _max_depth: int | None
    _max_disks: int | float

    def __init__(
        self,
        initial_disks: Sequence[KocikDisk],
        *,
        max_curvature: Scalar | None = None,
        max_depth: int | None = None,
        max_disks: int | float = DEFAULT_MAX_DISKS,
        track_edges: bool = True,
        track_processed_faces: bool = False,
    ) -> None:
        self._configure(
            initial_disks, max_curvature, max_depth, max_disks, track_edges, track_processed_faces
        )
        count = len(self._disks)

        # Two seeds may touch or be apart, but not share interior. For
        # oriented disks that is an inner product of at most -1; two outer
        # disks always share the region far from both.
        for i, j in combinations(range(count), 2):
            a, b = self._disks[i], self._disks[j]
            if (a.is_outer and b.is_outer) or a.inner_product(b) > -1:
                raise ValueError(f"Seed disks {i} and {j} overlap.")

        tangent = [
            (i, j)
            for i, j in combinations(range(count), 2)
            if self._disks[i].is_tangent_to(self._disks[j])
        ]
        if self._edges is not None:
            self._edges.update(dict.fromkeys(tangent))
        linked = set(tangent)
        for i, j, k in combinations(range(count), 3):
            if {(i, j), (i, k), (j, k)} <= linked:
                self._pending[(i, j, k)] = None

        if not self._pending:
            raise ValueError(
                "Seed disks contain no three mutually tangent disks, so nothing can be generated."
            )
        in_some_face = {index for face in self._pending for index in face}
        for index in range(count):
            if index not in in_some_face:
                raise ValueError(
                    f"Seed disk {index} is not part of any three mutually tangent seed disks."
                )

    def _configure(
        self,
        disks: Sequence[KocikDisk],
        max_curvature: object,
        max_depth: object,
        max_disks: int | float,
        track_edges: bool,
        track_processed_faces: bool,
    ) -> None:
        """Validate options and store the disks, without building the graph."""
        if len(disks) < 3:
            raise ValueError("At least 3 initial disks are required to form an Apollonian packing.")
        if max_curvature is not None and max_depth is not None:
            raise ValueError("Only one of `max_curvature` or `max_depth` may be specified.")
        if max_depth is not None:
            _check_max_depth(max_depth)
        self._max_depth = max_depth  # type: ignore[assignment]
        self._max_curvature = (
            None if max_curvature is None else _resolve_max_curvature(max_curvature)
        )
        _check_max_disks(max_disks)
        self._max_disks = max_disks
        if len(disks) > max_disks:
            raise ValueError(
                f"{len(disks)} seed disks is more than the limit of {max_disks} disks (`max_disks`)."
            )

        # Generation supports finite disks only, so reject other seeds here
        # and not part-way through a later generate() call.
        for index, disk in enumerate(disks):
            if not isinstance(disk, KocikDisk):
                raise ValueError(f"Seed disk {index} is not a KocikDisk.")
            if not disk.is_disk:
                raise ValueError(
                    f"Seed disk {index} is a {disk.geometry}; only finite disks are supported."
                )

        self._disks = []
        self._keys = set()
        self._parent_faces = []
        for disk in disks:
            self._append(disk, None)
        self._edges = {} if track_edges else None
        self._pending = {}
        self._deferred = {}
        self._processed = {} if track_processed_faces else None
        self._deferred_limit = None

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------
    @property
    def disks(self) -> list[KocikDisk]:
        return list(self._disks)

    @property
    def num_disks(self) -> int:
        return len(self._disks)

    @property
    def edges(self) -> list[Edge]:
        return list(self._edges or ())

    @property
    def pending_faces(self) -> list[Face]:
        return list(self._pending)

    @property
    def deferred_faces(self) -> list[Face]:
        return list(self._deferred)

    @property
    def processed_faces(self) -> list[ProcessedFace]:
        """One (i, j, k, child) record per disk a face produced."""
        return list(self._processed or ())

    @property
    def parent_faces(self) -> list[Face | None]:
        """For each disk, the face it was generated from; None for a seed."""
        return list(self._parent_faces)

    @property
    def track_edges(self) -> bool:
        return self._edges is not None

    @property
    def track_processed_faces(self) -> bool:
        return self._processed is not None

    def has(self, disk: KocikDisk) -> bool:
        """Whether a disk with exactly this geometry is in the packing."""
        return disk.key in self._keys

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    def generate(
        self,
        *,
        max_curvature: Scalar | None = None,
        max_depth: int | None = None,
        max_disks: int | float | None = None,
    ) -> None:
        """Add every disk within the limit.

        The limit is `max_depth` or `max_curvature`, from this call or the
        constructor; a packing has one kind, never both. If the packing
        reaches `max_disks` this raises, leaving a valid packing whose
        remaining faces are still pending.
        """
        depth_limit, curvature_limit, disk_limit = self._resolve_limits(
            max_curvature, max_depth, max_disks
        )
        self._revive_deferred(depth_limit, curvature_limit)

        batch = list(self._pending)
        self._pending.clear()
        while batch:
            try:
                proposals = [
                    (face, compute_descartes_candidates([self._disks[index] for index in face]))
                    for face in batch
                ]
            except ValueError:
                # Nothing from this batch was merged, so put it back.
                self._pending.update(dict.fromkeys(batch))
                raise

            next_faces: dict[Face, None] = {}
            for position, (face, candidates) in enumerate(proposals):
                for candidate in candidates:
                    if candidate.key in self._keys:
                        continue
                    if self._exceeds(candidate, depth_limit, curvature_limit):
                        self._deferred[face] = None
                        continue
                    if len(self._disks) >= disk_limit:
                        # Put this face and every face after it back, then the
                        # faces of the disks already added. Redoing this face is
                        # harmless: a disk it already added is then a duplicate.
                        # It is deferred again then, if it was deferred just now.
                        self._deferred.pop(face, None)
                        for unmerged, _ in proposals[position:]:
                            self._pending[unmerged] = None
                        self._pending.update(next_faces)
                        raise ValueError(
                            f"Generation stopped at the limit of {disk_limit} disks (`max_disks`). "
                            "The packing is valid and the remaining faces are still pending; "
                            "pass a higher `max_disks` to continue."
                        )

                    index = self._append(candidate, face)
                    i, j, k = face
                    if self._edges is not None:
                        for parent in face:
                            self._edges[(parent, index)] = None
                    if self._processed is not None:
                        self._processed[(i, j, k, index)] = None
                    for new_face in ((i, j, index), (i, k, index), (j, k, index)):
                        next_faces[new_face] = None

            batch = list(next_faces)

    def propose_disks_for_face(self, face: Sequence[int]) -> list[KocikDisk]:
        """The disks tangent to the three disks of `face`, without adding them."""
        return compute_descartes_candidates([self._disks[index] for index in self._face(face)])

    # ------------------------------------------------------------------
    # Transforms
    # ------------------------------------------------------------------
    def dilate(self, factor: Scalar, center: tuple[Scalar, Scalar] = (0, 0)) -> None:
        """Scale the whole packing by `factor` about `center`, in place.

        Edges, faces, depths and indexes are unchanged, because a scaling of
        the plane preserves tangency. A `max_curvature` limit is not rescaled:
        after scaling up, faces that were beyond it may be within it, and the
        next generate() looks at them again.
        """
        self._transform(lambda disk: disk.dilate(factor, center))
        self._deferred_limit = None

    def invert(self, circle: KocikDisk) -> None:
        """Invert the whole packing through `circle`, in place.

        Raises, changing nothing, if `circle` is not a finite disk or if any
        disk passes through its center (the image would be a half-plane).
        """
        self._transform(lambda disk: disk.invert(circle))
        self._deferred_limit = None

    def translate(self, dx: Scalar, dy: Scalar) -> None:
        """Move the whole packing by (dx, dy), in place. Deferred faces stay deferred."""
        self._transform(lambda disk: disk.translate(dx, dy))

    def _transform(self, image: Callable[[KocikDisk], KocikDisk]) -> None:
        # Every image is computed before any is stored, so a failure changes nothing.
        disks = [image(disk) for disk in self._disks]
        self._disks = disks
        self._keys = {disk.key for disk in disks}

    # ------------------------------------------------------------------
    # JSON
    # ------------------------------------------------------------------
    def to_json(self) -> dict[str, Any]:
        """The whole state as JSON-safe data, in the JavaScript library's format.

        `max_disks` is not saved: it describes the machine doing the work,
        not the packing.
        """
        disks = []
        for disk, parent in zip(self._disks, self._parent_faces, strict=True):
            record = disk.to_json()
            if parent is not None:
                record["parentFace"] = ":".join(map(str, parent))
            disks.append(record)

        state: dict[str, Any] = {
            "version": 1,
            "disks": disks,
            "edges": None if self._edges is None else [list(edge) for edge in self._edges],
            "pendingFaces": [list(face) for face in self._pending],
            "deferredFaces": [list(face) for face in self._deferred],
            "processedFaces": (
                None if self._processed is None else [list(face) for face in self._processed]
            ),
        }
        if self._deferred_limit is not None:
            state["deferredLimit"] = self._deferred_limit
        if self._max_depth is not None:
            state["maxDepth"] = self._max_depth
        if self._max_curvature is not None:
            state["maxCurvature"] = format_rational(self._max_curvature)
        return state

    @classmethod
    def from_json(
        cls,
        state: object,
        *,
        verify: bool = False,
        max_disks: int | float | None = None,
        truncate: bool = False,
    ) -> ApollonianPacking:
        """Rebuild a packing from parsed `to_json` output.

        The structure is checked (field types, exact coordinates, index
        ranges, duplicates); the geometry is trusted, so edges and faces are
        restored as written. Pass `verify=True` for data you do not control:
        it checks that every edge and face is a tangency and that every
        generated disk touches the face it came from. It does not prove the
        packing is complete or free of overlaps.

        A saved packing with more than `max_disks` disks is refused, unless
        `truncate=True`: then only the first `max_disks` disks are loaded and
        the faces of the disks left out go back to pending.
        """
        if not isinstance(state, dict):
            raise ValueError("A serialized ApollonianPacking must be an object.")
        if state.get("version") != 1 or isinstance(state.get("version"), bool):
            raise ValueError(
                f"Unsupported ApollonianPacking format version: {state.get('version')}."
            )

        def array(name: str) -> list[Any]:
            value = state.get(name)
            if not isinstance(value, list):
                raise ValueError(f"Serialized ApollonianPacking field `{name}` must be an array.")
            return value

        def array_or_null(name: str) -> list[Any] | None:
            return None if state.get(name) is None else array(name)

        limit = DEFAULT_MAX_DISKS if max_disks is None else max_disks
        _check_max_disks(limit)

        saved = array("disks")
        edges = array_or_null("edges")
        pending = list(array("pendingFaces"))
        deferred = array("deferredFaces")
        processed = array_or_null("processedFaces")

        if len(saved) > limit:
            if not truncate:
                raise ValueError(
                    f"The saved packing has {len(saved)} disks, more than the limit of {limit} "
                    "(`max_disks`). Pass a higher `max_disks`, or `truncate=True` to load only "
                    "the first disks."
                )
            cut = int(limit)

            # Records that name a disk being left out are dropped. Anything
            # malformed is kept, so the checks below still reject it.
            def kept(entry: Any) -> bool:
                return not isinstance(entry, list) or all(
                    not _is_index(item) or item < cut for item in entry
                )

            def face_key(entry: Any) -> Any:
                is_face = isinstance(entry, list) and len(entry) == 3 and all(map(_is_index, entry))
                return tuple(sorted(entry)) if is_face else None

            edges = None if edges is None else [entry for entry in edges if kept(entry)]
            processed = None if processed is None else [entry for entry in processed if kept(entry)]
            pending = [entry for entry in pending if kept(entry)]
            deferred = [entry for entry in deferred if kept(entry)]

            # The face that produced a left-out disk has work to do again. It
            # may also be deferred, when its other disk was beyond the limit;
            # it is then pending instead, and processing defers it once more.
            pending_keys = {face_key(entry) for entry in pending}
            reopened = set()
            for index, entry in enumerate(saved[cut:], start=cut):
                parent = entry.get("parentFace") if isinstance(entry, dict) else None
                if parent is None:
                    raise ValueError(
                        f"Cannot load only the first {cut} disks: disk {index} is a seed disk, "
                        "and seed disks cannot be left out."
                    )
                face = _parse_parent_face(parent)
                if face is None:
                    raise ValueError(
                        f"Serialized disk {index} has a `parentFace` that is not a valid face."
                    )
                key = tuple(sorted(face))
                if all(item < cut for item in face) and key not in pending_keys:
                    pending_keys.add(key)
                    reopened.add(key)
                    pending.append(list(face))
            deferred = [entry for entry in deferred if face_key(entry) not in reopened]
            saved = saved[:cut]

        disks = []
        parents: list[Face | None] = []
        for index, entry in enumerate(saved):
            disks.append(KocikDisk.from_json(entry))
            parent = entry.get("parentFace")
            face = _parse_parent_face(parent)
            if parent is not None and face is None:
                raise ValueError(
                    f"Serialized disk {index} has a `parentFace` that is not a valid face."
                )
            parents.append(face)

        max_curvature = state.get("maxCurvature")
        if max_curvature is not None and not isinstance(max_curvature, str):
            raise ValueError(
                "Serialized ApollonianPacking field `maxCurvature` must be a rational string."
            )
        deferred_limit = state.get("deferredLimit")
        if deferred_limit is not None and not isinstance(deferred_limit, str):
            raise ValueError("Serialized ApollonianPacking field `deferredLimit` must be a string.")

        packing = cls.__new__(cls)
        packing._configure(
            disks,
            max_curvature,
            state.get("maxDepth"),
            limit,
            edges is not None,
            processed is not None,
        )
        packing._parent_faces = parents
        packing._deferred_limit = deferred_limit
        count = len(disks)

        def indexes(entry: Any, length: int, what: str) -> list[int]:
            if (
                not isinstance(entry, list)
                or len(entry) != length
                or not all(_is_index(item) and item < count for item in entry)
            ):
                raise ValueError(
                    f"Serialized {what} {entry!r} must be {length} disk indexes below {count}."
                )
            return entry

        if packing._edges is not None:
            for entry in edges or []:
                i, j = sorted(indexes(entry, 2, "edge"))
                if i == j or (i, j) in packing._edges:
                    raise ValueError(f"Serialized edge [{i},{j}] is a self-loop or a duplicate.")
                packing._edges[(i, j)] = None

        for what, entries, store in (
            ("pending", pending, packing._pending),
            ("deferred", deferred, packing._deferred),
        ):
            for entry in entries:
                face = packing._face(indexes(entry, 3, f"{what} face"))
                if face in packing._pending or face in packing._deferred:
                    raise ValueError(f"Serialized {what} face {entry!r} is a duplicate.")
                store[face] = None

        if packing._processed is not None:
            for entry in processed or []:
                *parent_indexes, child = indexes(entry, 4, "processed face")
                record = (*packing._face(parent_indexes), child)
                if record in packing._processed:
                    raise ValueError(f"Serialized processed face {entry!r} is a duplicate.")
                packing._processed[record] = None

        if verify:
            packing._verify()
        return packing

    def _verify(self) -> None:
        # Checks restored geometry: every edge and face is a tangency, and
        # every generated disk touches the face it came from.
        def tangent(i: int, j: int) -> bool:
            return self._disks[i].is_tangent_to(self._disks[j])

        def is_face(face: Sequence[int]) -> bool:
            return all(tangent(i, j) for i, j in combinations(face, 2))

        for i, j in self._edges or ():
            if not tangent(i, j):
                raise ValueError(f"Serialized edge [{i},{j}] joins disks that are not tangent.")

        for what, faces in (("pending", self._pending), ("deferred", self._deferred)):
            for face in faces:
                if not is_face(face):
                    raise ValueError(
                        f"Serialized {what} face {list(face)} is not three mutually tangent disks."
                    )

        for i, j, k, child in self._processed or ():
            if not is_face((i, j, k)):
                raise ValueError(
                    f"Serialized processed face [{i},{j},{k}] is not three mutually tangent disks."
                )
            if not all(tangent(parent, child) for parent in (i, j, k)):
                raise ValueError(
                    f"Serialized processed face [{i},{j},{k}]: disk {child} is not tangent to its face."
                )

        for index, parent_face in enumerate(self._parent_faces):
            if parent_face is None:
                continue
            try:
                face = self._face(parent_face)
            except ValueError:
                raise ValueError(
                    f"Serialized disk {index} has a `parentFace` that is not a valid face."
                ) from None
            if index in face or not all(tangent(parent, index) for parent in face):
                raise ValueError(
                    f"Serialized disk {index} is not tangent to its parent face {list(parent_face)}."
                )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _append(self, disk: KocikDisk, parent_face: Face | None) -> int:
        if disk.key in self._keys:
            raise ValueError("Cannot add duplicate disk to packing.")
        self._keys.add(disk.key)
        self._disks.append(disk)
        self._parent_faces.append(parent_face)
        return len(self._disks) - 1

    def _face(self, indexes: object) -> Face:
        """Check three distinct disk indexes and return them sorted."""
        count = len(self._disks)
        if (
            not isinstance(indexes, (list, tuple))
            or len(indexes) != 3
            or not all(_is_index(index) and index < count for index in indexes)
            or len(set(indexes)) != 3
        ):
            raise ValueError(
                f"{indexes!r} is not a valid face: expected three distinct disk indexes below {count}."
            )
        i, j, k = sorted(indexes)
        return (i, j, k)

    @staticmethod
    def _exceeds(disk: KocikDisk, max_depth: int | None, max_curvature: Fraction | None) -> bool:
        if max_depth is not None and (disk.depth or 0) > max_depth:
            return True
        return max_curvature is not None and abs(disk.vector_beta) > max_curvature

    def _resolve_limits(
        self, max_curvature: object, max_depth: object, max_disks: int | float | None
    ) -> tuple[int | None, Fraction | None, int | float]:
        # A packing has one kind of limit, set by the constructor or by a
        # call: a depth limit and a curvature limit are never combined.
        if (
            (max_curvature is not None and max_depth is not None)
            or (max_curvature is not None and self._max_depth is not None)
            or (max_depth is not None and self._max_curvature is not None)
        ):
            raise ValueError("Only one of `max_curvature` or `max_depth` may be specified.")

        if max_depth is not None:
            _check_max_depth(max_depth)
        depth: int | None = self._max_depth if max_depth is None else max_depth  # type: ignore[assignment]
        curvature = (
            self._max_curvature if max_curvature is None else _resolve_max_curvature(max_curvature)
        )
        if depth is None and curvature is None:
            raise ValueError("Generation requires either `max_depth` or `max_curvature`.")

        disk_limit = self._max_disks if max_disks is None else max_disks
        _check_max_disks(disk_limit)
        return depth, curvature, disk_limit

    def _revive_deferred(self, max_depth: int | None, max_curvature: Fraction | None) -> None:
        # Deferred faces were judged against one limit. Under a different
        # limit they may be within range, so they go back in the queue.
        # The text of this label is part of the JSON format. It is built
        # without format_rational so that a long limit fails on saving, not here.
        if max_depth is not None:
            limit = f"maxDepth:{max_depth}"
        else:
            assert max_curvature is not None
            limit = f"maxCurvature:{max_curvature}"
        if limit != self._deferred_limit:
            self._pending.update(self._deferred)
            self._deferred.clear()
        self._deferred_limit = limit
