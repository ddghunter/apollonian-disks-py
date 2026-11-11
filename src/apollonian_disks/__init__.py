"""Exact Apollonian disk packings in Kocik's disk coordinates."""

from .disks import (
    MAX_RATIONAL_LENGTH,
    EuclideanDisk,
    KocikDisk,
    Point,
    format_rational,
    parse_rational,
)
from .packing import (
    DEFAULT_MAX_DISKS,
    ApollonianPacking,
    compute_descartes_candidates,
    is_descartes_configuration,
)

__all__ = [
    "DEFAULT_MAX_DISKS",
    "MAX_RATIONAL_LENGTH",
    "ApollonianPacking",
    "EuclideanDisk",
    "KocikDisk",
    "Point",
    "compute_descartes_candidates",
    "format_rational",
    "is_descartes_configuration",
    "parse_rational",
]
