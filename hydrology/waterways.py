"""Where a stored drainage path first stays beside a mapped river or stream.

The match uses the path already traced. It does not rerun D8, move the path
onto the mapped line, or extend the path past the study window.

A join requires three consecutive path cells within 60 m of the same
OpenStreetMap way, and the first of those cells must drain at least 50 km².
That is the class of channel the feasibility study found beside mapped lines.
A single nearby cell is not a join. A smaller branch is not reported.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from hydrology.grid import meters_per_degree
from hydrology.study import REPO

DEFAULT_OSM_PATH = REPO / "feasibility" / "data" / "osm_kunah.json"

JOIN_TOLERANCE_M = 60.0
JOIN_RUN_CELLS = 3
JOIN_MIN_UPSTREAM_KM2 = 50.0
WATERWAY_TAGS = frozenset({"river", "stream"})

WATERWAY_JOIN_NOTE = (
    "The calculated path stays within 60 m of this mapped line for at least three cells, "
    "at a point that drains at least 50 km². This map is incomplete and is not a survey. "
    "This is not a measured point where water enters a river."
)


def parse_osm_waterways(document: dict) -> list[dict]:
    """Read river and stream ways. Names are kept as mapped, including a missing name."""
    ways: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for element in document.get("elements", []):
        tags = element.get("tags") or {}
        kind = tags.get("waterway")
        if element.get("type") != "way" or kind not in WATERWAY_TAGS:
            continue
        osm_id = int(element["id"])
        key = ("way", osm_id)
        if key in seen:
            continue
        seen.add(key)
        geometry = element.get("geometry") or []
        coordinates = [
            [float(point["lon"]), float(point["lat"])]
            for point in geometry
            if "lon" in point and "lat" in point
        ]
        if len(coordinates) < 2:
            continue
        name = tags.get("name")
        if isinstance(name, str):
            name = name.strip() or None
        else:
            name = None
        ways.append(
            {
                "osm_type": "way",
                "osm_id": osm_id,
                "name": name,
                "waterway": kind,
                "coordinates": coordinates,
            }
        )
    return ways


class WaterwayIndex:
    """Mapped ways converted once into local metres for distance checks."""

    def __init__(self, ways: list[dict], latitude_deg: float) -> None:
        self.ways = ways
        self.latitude_deg = float(latitude_deg)
        metres_lat, metres_lon = meters_per_degree(self.latitude_deg)
        self._metres_lat = metres_lat
        self._metres_lon = metres_lon
        self._segments: list[tuple[np.ndarray, np.ndarray]] = []
        for way in ways:
            coords = np.asarray(way["coordinates"], dtype=np.float64)
            xy = self._to_xy(coords[:, 0], coords[:, 1])
            self._segments.append((xy[:-1], xy[1:] - xy[:-1]))

    def _to_xy(self, longitude, latitude) -> np.ndarray:
        lon = np.asarray(longitude, dtype=np.float64)
        lat = np.asarray(latitude, dtype=np.float64)
        return np.column_stack([lon * self._metres_lon, lat * self._metres_lat])

    def _distance_to_way(self, points: np.ndarray, start: np.ndarray, step: np.ndarray) -> np.ndarray:
        length2 = np.maximum((step * step).sum(axis=1), 1e-12)
        out = np.empty(len(points), dtype=np.float64)
        for begin in range(0, len(points), 250):
            batch = points[begin : begin + 250]
            offset = batch[:, None, :] - start[None, :, :]
            fraction = np.clip((offset * step[None, :, :]).sum(axis=2) / length2, 0.0, 1.0)
            closest = start[None, :, :] + fraction[:, :, None] * step[None, :, :]
            out[begin : begin + 250] = np.sqrt(((batch[:, None, :] - closest) ** 2).sum(axis=2).min(axis=1))
        return out

    def join(self, vertices: list[dict]) -> dict | None:
        """First sustained match, or None. The returned point is a path cell centre."""
        run = JOIN_RUN_CELLS
        if len(vertices) < run or not self._segments:
            return None
        points = self._to_xy(
            [vertex["longitude"] for vertex in vertices],
            [vertex["latitude"] for vertex in vertices],
        )
        distances = np.vstack(
            [self._distance_to_way(points, start, step) for start, step in self._segments]
        )
        areas = np.asarray([float(vertex["upstream_area_km2"]) for vertex in vertices], dtype=np.float64)
        for index in range(len(vertices) - run + 1):
            if areas[index] < JOIN_MIN_UPSTREAM_KM2:
                continue
            window = distances[:, index : index + run]
            matched = np.all(window <= JOIN_TOLERANCE_M, axis=1)
            if not np.any(matched):
                continue
            gaps = np.where(matched, window[:, 0], np.inf)
            chosen = int(np.argmin(gaps))
            return _public_join(self.ways[chosen], vertices[index], float(gaps[chosen]))
        return None


def _public_join(way: dict, vertex: dict, gap_m: float) -> dict:
    return {
        "osm_type": way["osm_type"],
        "osm_id": way["osm_id"],
        "name": way["name"],
        "waterway": way["waterway"],
        "latitude": float(vertex["latitude"]),
        "longitude": float(vertex["longitude"]),
        "distance_along_path_m": float(vertex["distance_from_start_m"]),
        "gap_m": gap_m,
        "upstream_area_km2": float(vertex["upstream_area_km2"]),
        "verified": False,
        "source": "openstreetmap",
        "note": WATERWAY_JOIN_NOTE,
        "geometry": way["coordinates"],
    }


def load_osm_waterways(path: Path, latitude_deg: float) -> WaterwayIndex:
    """Read the existing extract. This does not download OpenStreetMap again."""
    document = json.loads(path.read_text(encoding="utf-8"))
    return WaterwayIndex(parse_osm_waterways(document), latitude_deg)
