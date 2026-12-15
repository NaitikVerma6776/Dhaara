"""Mapped schools and hospitals, and whether their drainage meets a selected path.

A facility is connected only when the downstream cells of its own DEM cell
share a cell with the selected path. Distance in metres along that path is
taken from the path itself. A short straight-line gap is not a connection.

The walk uses the stored D8 pointers. This module does not run priority flood
or compute a new direction grid.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from hydrology.d8 import trace_from
from hydrology.grid import lonlat_to_rc
from hydrology.path import cell_latitude, cell_longitude
from hydrology.study import REPO

DEFAULT_OSM_PATH = REPO / "feasibility" / "data" / "osm_kunah.json"

# Tags present in the Overpass extract. The amenity value is kept as mapped.
FACILITY_AMENITIES = frozenset({"school", "college", "university", "hospital", "clinic", "doctors"})

FACILITY_NOTICE = (
    "This dataset is incomplete. Facilities are mapped in OpenStreetMap "
    "and are not independently verified."
)
OSM_ATTRIBUTION = "© OpenStreetMap contributors, ODbL"


def parse_osm_facilities(document: dict) -> list[dict]:
    """Read facility points from an Overpass JSON document.

    A node uses its own coordinate. A way uses the mean of its geometry,
    ignoring a repeated closing vertex. An element without a coordinate is
    returned with empty latitude and longitude and is not given a stand-in
    point. The same OpenStreetMap type and id is kept once, in file order.
    """
    places: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for element in document.get("elements", []):
        tags = element.get("tags") or {}
        amenity = tags.get("amenity")
        if amenity not in FACILITY_AMENITIES:
            continue
        osm_type = str(element.get("type") or "")
        osm_id = int(element["id"])
        key = (osm_type, osm_id)
        if key in seen:
            continue
        seen.add(key)
        latitude, longitude = _element_point(element)
        name = tags.get("name")
        if isinstance(name, str):
            name = name.strip() or None
        else:
            name = None
        osm_source = tags.get("source")
        if not isinstance(osm_source, str) or not osm_source.strip():
            osm_source = None
        places.append(
            {
                "osm_type": osm_type,
                "osm_id": osm_id,
                "name": name,
                "amenity": amenity,
                "category": amenity,
                "latitude": latitude,
                "longitude": longitude,
                "source": "openstreetmap",
                "osm_source": osm_source,
                "verified": False,
            }
        )
    return places


def _element_point(element: dict) -> tuple[float | None, float | None]:
    if element.get("type") == "node" and "lat" in element and "lon" in element:
        return float(element["lat"]), float(element["lon"])
    geometry = element.get("geometry") or []
    points = [(float(item["lat"]), float(item["lon"])) for item in geometry if "lat" in item and "lon" in item]
    if len(points) >= 2 and points[0] == points[-1]:
        points = points[:-1]
    if not points:
        return None, None
    return (
        sum(point[0] for point in points) / len(points),
        sum(point[1] for point in points) / len(points),
    )


def index_facilities(
    records: list[dict],
    receiver: np.ndarray,
    elevation: np.ndarray,
    geo: dict,
) -> "FacilityCatalog":
    """Snap each placed facility to the DEM and walk its stored downstream cells."""
    rows, cols = receiver.shape[:2]
    placed: list[dict] = []
    for record in records:
        if record["latitude"] is None or record["longitude"] is None:
            continue
        place = dict(record)
        row, col = lonlat_to_rc(geo, float(record["longitude"]), float(record["latitude"]))
        if not (0 <= row < rows and 0 <= col < cols):
            place["row"] = None
            place["col"] = None
            place["trace_status"] = "outside_study_area"
            place["cells"] = []
            place["drainage_path"] = []
            placed.append(place)
            continue
        status, cells = _downstream_cells(receiver, elevation, row, col)
        place["row"] = int(row)
        place["col"] = int(col)
        place["trace_status"] = status
        place["cells"] = cells
        place["drainage_path"] = _chain_coordinates(cells, geo)
        placed.append(place)
    return FacilityCatalog(placed)


def _chain_coordinates(cells: list[tuple[int, int]], geo: dict) -> list[list[float]]:
    """Cell centres of a chain already walked from the stored pointers.

    The order is the stored downstream order. No new route is calculated.
    """
    origin_lat = float(geo["origin_lat"])
    origin_lon = float(geo["origin_lon"])
    row0 = int(geo["row0"])
    col0 = int(geo["col0"])
    return [
        [
            cell_longitude(origin_lon, col0, col),
            cell_latitude(origin_lat, row0, row),
        ]
        for row, col in cells
    ]


def _downstream_cells(
    receiver: np.ndarray,
    elevation: np.ndarray,
    row: int,
    col: int,
) -> tuple[str, list[tuple[int, int]]]:
    """Follow stored pointers. A missing elevation ends the chain before that cell."""
    if not math.isfinite(float(elevation[row, col])):
        return "missing_elevation", []
    cells: list[tuple[int, int]] = []
    for cell_row, cell_col in trace_from(receiver, row, col):
        if not math.isfinite(float(elevation[cell_row, cell_col])):
            break
        cells.append((int(cell_row), int(cell_col)))
    if not cells:
        return "missing_elevation", []
    return "traced", cells


class FacilityCatalog:
    """Facilities and their downstream cells, loaded once with the grid."""

    def __init__(self, places: list[dict]) -> None:
        self.places = places

    def counts(self) -> dict[str, int]:
        counts = {"school": 0, "college": 0, "hospital": 0, "clinic": 0}
        for place in self.places:
            amenity = place["amenity"]
            counts[amenity] = counts.get(amenity, 0) + 1
        return counts

    def geojson(self) -> dict:
        features = []
        for place in self.places:
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [place["longitude"], place["latitude"]],
                    },
                    "properties": _public_place(place),
                }
            )
        return {
            "type": "FeatureCollection",
            "source": "openstreetmap",
            "attribution": OSM_ATTRIBUTION,
            "verified": False,
            "notice": FACILITY_NOTICE,
            "counts": self.counts(),
            "features": features,
        }

    def connected_to(self, vertices: list[dict]) -> list[dict]:
        """Facilities whose downstream cells meet this path.

        The meeting cell is the shared cell farthest upstream on the selected
        path. ``distance_along_path_m`` is that cell's distance from the
        selected start, already measured along the path.
        """
        by_cell: dict[tuple[int, int], dict] = {}
        for vertex in vertices:
            by_cell[(int(vertex["row"]), int(vertex["col"]))] = vertex
        connected: list[dict] = []
        for place in self.places:
            if place.get("trace_status") != "traced":
                continue
            meeting: dict | None = None
            best_distance: float | None = None
            for cell in place["cells"]:
                vertex = by_cell.get(cell)
                if vertex is None:
                    continue
                distance = float(vertex["distance_from_start_m"])
                if best_distance is None or distance < best_distance:
                    best_distance = distance
                    meeting = vertex
            if meeting is None or best_distance is None:
                continue
            connected.append(
                {
                    "osm_type": place["osm_type"],
                    "osm_id": place["osm_id"],
                    "name": place["name"],
                    "amenity": place["amenity"],
                    "category": place["category"],
                    "latitude": place["latitude"],
                    "longitude": place["longitude"],
                    "source": "openstreetmap",
                    "osm_source": place["osm_source"],
                    "verified": False,
                    "meeting_row": int(meeting["row"]),
                    "meeting_col": int(meeting["col"]),
                    "meeting_latitude": float(meeting["latitude"]),
                    "meeting_longitude": float(meeting["longitude"]),
                    "distance_along_path_m": best_distance,
                }
            )
        connected.sort(
            key=lambda item: (
                item["distance_along_path_m"],
                item["name"] is None,
                item["name"] or "",
                item["osm_type"],
                item["osm_id"],
            )
        )
        return connected


def _public_place(place: dict) -> dict:
    return {
        "osm_type": place["osm_type"],
        "osm_id": place["osm_id"],
        "name": place["name"],
        "amenity": place["amenity"],
        "category": place["category"],
        "source": "openstreetmap",
        "osm_source": place["osm_source"],
        "verified": False,
        "in_window": place["trace_status"] != "outside_study_area",
        "trace_status": place["trace_status"],
        "drainage_path": place.get("drainage_path") or [],
    }


def load_osm_catalog(
    path: Path,
    receiver: np.ndarray,
    elevation: np.ndarray,
    geo: dict,
) -> FacilityCatalog:
    """Parse the extract and trace each facility on the stored direction grid."""
    document = json.loads(path.read_text(encoding="utf-8"))
    return index_facilities(parse_osm_facilities(document), receiver, elevation, geo)
