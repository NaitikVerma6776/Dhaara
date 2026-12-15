"""Parameters locked by the Kunah Khad feasibility run.

These values are the ones that produced the GO result. They are not tuned
to force a later check to pass.
"""

from __future__ import annotations

# Published Kunah Khad basin extent (Kumar 2013; Sharma & Banyal 2024),
# padded by 0.01 degree so flow is not clipped on the boundary.
BASIN = {
    "south": 31.0 + 34 / 60 + 17 / 3600,
    "north": 31.0 + 46 / 60 + 36 / 3600,
    "west": 76.0 + 21 / 60 + 59 / 3600,
    "east": 76.0 + 40 / 60 + 31 / 3600,
}
PAD = 0.01
PIXEL_DEG = 1.0 / 3600.0

# 8-neighbour offsets, row increases south.
# Index 1 is due north (row offset -1). That index must stay non-negative.
# Receiver code -1 means no downhill neighbour, not a direction.
OFFSETS = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)

EPSILON_M = 0.001

# OpenStreetMap node used to check the geotransform.
HAMIRPUR_LON = 76.5254488
HAMIRPUR_LAT = 31.6848695

# Cell centre of the longest conditioned hillslope trace in the feasibility run.
HILLSIDE_LON = 76.6048611111111
HILLSIDE_LAT = 31.698194444444443
