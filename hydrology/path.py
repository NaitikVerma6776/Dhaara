"""Downstream path from a snapped cell on a precomputed D8 grid.

Path length is the sum of the eight-neighbour step lengths. It is not the
straight distance from the first cell to the last.
"""

from __future__ import annotations

import math

import numpy as np

from hydrology.constants import PIXEL_DEG
from hydrology.d8 import step, trace_from

TRACE_LIMIT = 20000

CHANNEL_NOTE = (
    "Cells on this path that drain at least 50 km² matched mapped waterways closely "
    "in the feasibility study. Smaller branches did not have a complete stream map to check against."
)
OUTLET_NOTE = "This cell has no downhill neighbour inside the study window."
STOPPED_NOTE = (
    "This path stopped before a cell with no downhill neighbour. "
    "The line was not extended past that stop."
)


def cell_latitude(origin_lat: float, row0: int, row: int) -> float:
    """Latitude of a cell centre. Same placement as ``cell_centers``."""
    return origin_lat - (row0 + row + 0.5) * PIXEL_DEG


def cell_longitude(origin_lon: float, col0: int, col: int) -> float:
    """Longitude of a cell centre. Same placement as ``cell_centers``."""
    return origin_lon + (col0 + col + 0.5) * PIXEL_DEG


def _stop_reason(receiver: np.ndarray, cells: list[tuple[int, int]], limit: int) -> tuple[str, bool]:
    """Why ``trace_from`` stopped, and whether that stop is an outlet."""
    rows, cols = receiver.shape[:2]
    row, col = cells[-1]
    nxt = step(receiver, row, col)
    if nxt is None:
        return "outlet", True
    nr, nc = nxt
    if not (0 <= nr < rows and 0 <= nc < cols):
        return "left_window", False
    if len(cells) >= limit:
        return "step_limit", False
    return "cycle", False


def _clip_missing_elevation(
    cells: list[tuple[int, int]],
    elevation: np.ndarray,
) -> tuple[list[tuple[int, int]], str | None]:
    """Drop the first missing cell and everything downstream of it."""
    for index, (row, col) in enumerate(cells):
        if not math.isfinite(float(elevation[row, col])):
            return cells[:index], "missing_elevation"
    return cells, None


def describe_path(
    receiver: np.ndarray,
    elevation: np.ndarray,
    lift: np.ndarray,
    upstream_cells: np.ndarray,
    *,
    origin_lat: float,
    origin_lon: float,
    row0: int,
    col0: int,
    dy: float,
    dx: float,
    cell_area_m2: float,
    row: int,
    col: int,
    request_latitude: float,
    request_longitude: float,
    limit: int = TRACE_LIMIT,
) -> dict:
    """Walk stored receivers and describe the cells that were actually visited.

    A missing elevation stops the walk. The function does not invent a height
    or a straight line across the gap.
    """
    if not math.isfinite(float(elevation[row, col])):
        return {"error": "missing_elevation"}

    walked = trace_from(receiver, row, col, limit=limit)
    end_reason, reached_outlet = _stop_reason(receiver, walked, limit)
    cells, missing = _clip_missing_elevation(walked, elevation)
    if not cells:
        return {"error": "missing_elevation"}
    if missing is not None:
        end_reason = missing
        reached_outlet = False

    start_lat = cell_latitude(origin_lat, row0, cells[0][0])
    start_lon = cell_longitude(origin_lon, col0, cells[0][1])
    metres_per_degree_lat = dy / PIXEL_DEG
    metres_per_degree_lon = dx / PIXEL_DEG
    snap_distance_m = math.hypot(
        (request_latitude - start_lat) * metres_per_degree_lat,
        (request_longitude - start_lon) * metres_per_degree_lon,
    )

    coordinates: list[list[float]] = []
    vertices: list[dict] = []
    distance_m = 0.0
    max_lift = 0.0
    modified_count = 0
    for index, (r, c) in enumerate(cells):
        if index:
            pr, pc = cells[index - 1]
            distance_m += math.hypot((r - pr) * dy, (c - pc) * dx)
        lat = cell_latitude(origin_lat, row0, r)
        lon = cell_longitude(origin_lon, col0, c)
        elevation_m = float(elevation[r, c])
        lift_m = float(lift[r, c])
        modified = lift_m > 0.0
        if modified:
            modified_count += 1
        if lift_m > max_lift:
            max_lift = lift_m
        upstream_area = float(upstream_cells[r, c]) * cell_area_m2 / 1e6
        coordinates.append([lon, lat])
        vertices.append(
            {
                "row": int(r),
                "col": int(c),
                "latitude": lat,
                "longitude": lon,
                "elevation_m": elevation_m,
                "conditioned_elevation_m": elevation_m + lift_m,
                "lift_m": lift_m,
                "modified": modified,
                "upstream_area_km2": upstream_area,
                "distance_from_start_m": distance_m,
            }
        )

    note = None
    if end_reason == "outlet" and len(cells) == 1:
        note = OUTLET_NOTE
    elif not reached_outlet:
        note = STOPPED_NOTE

    return {
        "snapped_cell": {
            "row": int(cells[0][0]),
            "col": int(cells[0][1]),
            "latitude": start_lat,
            "longitude": start_lon,
            "snap_distance_m": snap_distance_m,
        },
        "start_elevation_m": vertices[0]["elevation_m"],
        "end_elevation_m": vertices[-1]["elevation_m"],
        "path_length_m": distance_m,
        "max_lift_on_path_m": max_lift,
        "modified_cell_count": modified_count,
        "cell_count": len(cells),
        "reached_outlet": reached_outlet,
        "end_reason": end_reason,
        "upstream_area_km2": vertices[0]["upstream_area_km2"],
        "path": {"type": "LineString", "coordinates": coordinates},
        "vertices": vertices,
        "channel_note": CHANNEL_NOTE,
        "note": note,
    }
