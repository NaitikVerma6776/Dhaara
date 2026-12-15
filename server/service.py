"""Turn a latitude and longitude into a drainage-path response.

Status codes live here so the hydrology functions stay free of HTTP.
"""

from __future__ import annotations

from hydrology.path import describe_path
from server.grid_store import GridStore

STUDY_NAME = "Kunah Khad"
STATEMENTS = [
    "Drainage geometry from a 30 m surface model. Not a flood forecast.",
    "Facilities are places mapped in OpenStreetMap. They are not a verified inventory and this map does not say whether they are safe.",
    "Mapped waterways are incomplete. Small computed branches were not confirmed against a full stream survey.",
]


def study_document(store: GridStore) -> dict:
    return {
        "name": STUDY_NAME,
        "bounds": store.bounds(),
        "shape": [int(store.elevation.shape[0]), int(store.elevation.shape[1])],
        "cell_height_m": store.dy,
        "cell_width_m": store.dx,
        "cell_area_m2": store.cell_area_m2,
        "max_upstream_area_km2": store.max_upstream_area_km2,
        "cells_raised": store.cells_raised,
        "statements": list(STATEMENTS),
        "citation": store.citation,
        "dem": store.dem,
        "facility_counts": store.facility_catalog.counts() if store.facility_catalog is not None else {},
    }


def outside_body(store: GridStore) -> dict:
    return {
        "error": "outside_study_area",
        "bounds": store.bounds(),
        "path": {"type": "LineString", "coordinates": []},
    }


def trace_selection(store: GridStore, latitude: float, longitude: float) -> tuple[int, dict]:
    """Snap, walk the stored pointers, and return an HTTP status plus a JSON body."""
    if not store.ready or store.elevation is None or store.flow is None:
        return 503, {"error": "grid_not_loaded"}
    # The loaded cells are the study area. Edge centres can sit a few metres
    # outside the clip rectangle, because the rectangle cuts through those pixels.
    # A point whose nearest cell is off the grid is rejected and is not pulled inward.
    row, col = store.snap(latitude, longitude)
    if not store.in_grid(row, col):
        return 422, outside_body(store)
    described = describe_path(
        store.flow,
        store.elevation,
        store.lift,
        store.upstream,
        origin_lat=store.origin_lat,
        origin_lon=store.origin_lon,
        row0=store.row0,
        col0=store.col0,
        dy=store.dy,
        dx=store.dx,
        cell_area_m2=store.cell_area_m2,
        row=row,
        col=col,
        request_latitude=latitude,
        request_longitude=longitude,
    )
    if described.get("error") == "missing_elevation":
        return 422, {"error": "missing_elevation"}
    catalog = store.facility_catalog
    described["connected_facilities"] = catalog.connected_to(described["vertices"]) if catalog is not None else []
    waterways = store.waterways
    described["waterway_join"] = waterways.join(described["vertices"]) if waterways is not None else None
    return 200, described
