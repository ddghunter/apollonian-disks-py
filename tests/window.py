"""The Apollonian window: an outer unit circle and the disks inside it."""

from apollonian_disks import KocikDisk

MAIN = KocikDisk(0, 0, -1)
LEFT = KocikDisk(-1, 0, 2)
RIGHT = KocikDisk(1, 0, 2)
TOP = KocikDisk(0, 2, 3)
BOTTOM = KocikDisk(0, -2, 3)
# Tangent to LEFT, RIGHT and TOP, on the other side from MAIN.
CONJUGATE = KocikDisk(0, 4, 15)
SEEDS = [MAIN, LEFT, RIGHT]
