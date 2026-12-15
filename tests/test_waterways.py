"""Sustained waterway matches. Distance is to one mapped line, not the nearest line anywhere."""

import numpy as np
import pytest
from fastapi.testclient import TestClient

from hydrology.grid import meters_per_degree
from hydrology.waterways import (
    JOIN_MIN_UPSTREAM_KM2,
    WATERWAY_JOIN_NOTE,
    WaterwayIndex,
    parse_osm_waterways,
)
from server.main import create_app

LAT = 31.67402777777778
LON = 76.5
METRES_LAT, METRES_LON = meters_per_degree(LAT)


def _at(east_m: float, north_m: float) -> tuple[float, float]:
    return LAT + north_m / METRES_LAT, LON + east_m / METRES_LON


def _way(osm_id: int, kind: str, name: str | None, points: list[tuple[float, float]]) -> dict:
    tags = {"waterway": kind}
    if name is not None:
        tags["name"] = name
    return {
        "type": "way",
        "id": osm_id,
        "tags": tags,
        "geometry": [{"lon": lon, "lat": lat} for lat, lon in points],
    }


def _line(east_m: float, north_from: float, north_to: float) -> list[tuple[float, float]]:
    return [_at(east_m, north) for north in (north_from, (north_from + north_to) / 2, north_to)]


def _vertex(index: int, east_m: float, area: float) -> dict:
    latitude, longitude = _at(east_m, -index * 30.0)
    return {
        "latitude": latitude,
        "longitude": longitude,
        "distance_from_start_m": index * 30.0,
        "upstream_area_km2": area,
    }


def _index(ways: list[dict]) -> WaterwayIndex:
    return WaterwayIndex(parse_osm_waterways({"elements": ways}), LAT)


def test_first_sustained_run_of_an_unnamed_stream_is_the_join():
    path = [_vertex(index, 40.0, 10.0) for index in range(10)]
    path += [_vertex(index, 40.0, 60.0) for index in range(10, 16)]
    catalog = _index(
        [
            _way(1, "stream", None, _line(0.0, 50.0, -600.0)),
            _way(2, "river", "Beas", _line(35.0, -400.0, -700.0)),
        ]
    )
    joined = catalog.join(path)
    assert joined is not None
    assert joined["osm_id"] == 1
    assert joined["name"] is None
    assert joined["waterway"] == "stream"
    assert joined["verified"] is False
    assert joined["source"] == "openstreetmap"
    assert joined["distance_along_path_m"] == 300.0
    assert joined["upstream_area_km2"] == 60.0
    assert joined["gap_m"] == pytest.approx(40.0, abs=0.5)
    assert [joined["longitude"], joined["latitude"]] == [path[10]["longitude"], path[10]["latitude"]]
    assert joined["note"] == WATERWAY_JOIN_NOTE
    assert len(path) == 16


def test_a_single_nearby_cell_is_not_a_join():
    path = [_vertex(index, 200.0, 80.0) for index in range(8)]
    path[4] = _vertex(4, 40.0, 80.0)
    catalog = _index([_way(1, "river", None, _line(0.0, 50.0, -400.0))])
    assert catalog.join(path) is None
    assert len(path) == 8


def test_a_path_far_from_every_way_has_no_join():
    path = [_vertex(index, 200.0, 80.0) for index in range(6)]
    catalog = _index([_way(1, "stream", "Beas", _line(0.0, 50.0, -400.0))])
    assert catalog.join(path) is None


def test_a_close_run_below_50_square_kilometres_is_not_a_join():
    path = [_vertex(index, 20.0, JOIN_MIN_UPSTREAM_KM2 - 1.0) for index in range(6)]
    catalog = _index([_way(1, "river", None, _line(0.0, 50.0, -400.0))])
    assert catalog.join(path) is None


def test_when_two_ways_qualify_together_the_closer_one_is_kept():
    path = [_vertex(index, 40.0, 80.0) for index in range(5)]
    catalog = _index(
        [
            _way(1, "stream", None, _line(0.0, 50.0, -400.0)),
            _way(2, "river", "Beas", _line(25.0, 50.0, -400.0)),
        ]
    )
    joined = catalog.join(path)
    assert joined is not None
    assert joined["osm_id"] == 2
    assert joined["name"] == "Beas"
    assert joined["gap_m"] == pytest.approx(15.0, abs=0.5)


def test_live_hillside_join_does_not_change_facility_counts():
    app = create_app()
    with TestClient(app) as client:
        traced = client.post(
            "/api/trace",
            json={"latitude": 31.698194444444443, "longitude": 76.6048611111111},
        )
        assert traced.status_code == 200
        body = traced.json()
        assert body["cell_count"] == 1453
        assert len(body["connected_facilities"]) == 29
        facilities = client.get("/api/facilities").json()
        linked = {(item["osm_type"], item["osm_id"]) for item in body["connected_facilities"]}
        assert len(facilities["features"]) - len(linked) == 13
        joined = body["waterway_join"]
        assert joined["osm_type"] == "way"
        assert joined["osm_id"] == 284637232
        assert joined["name"] is None
        assert joined["waterway"] == "stream"
        assert joined["verified"] is False
        assert joined["latitude"] == pytest.approx(31.63875)
        assert joined["longitude"] == pytest.approx(76.54736111111112)
        assert joined["distance_along_path_m"] == pytest.approx(10722.1, abs=1.0)
        assert joined["gap_m"] == pytest.approx(17.9, abs=0.5)
        assert joined["upstream_area_km2"] == pytest.approx(104.49, abs=0.1)
        assert joined["note"] == WATERWAY_JOIN_NOTE
        assert len(joined["geometry"]) >= 2
        assert np.isfinite(joined["gap_m"])
