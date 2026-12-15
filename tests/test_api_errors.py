"""HTTP checks for the drainage API, using the processed Kunah grids."""

import math
import sys

import numpy as np
import pytest
from fastapi.testclient import TestClient

from hydrology.constants import HAMIRPUR_LAT, HAMIRPUR_LON, HILLSIDE_LAT, HILLSIDE_LON
from hydrology.path import cell_latitude, cell_longitude
from hydrology.study import EXPECTED_TRACE_CELLS, EXPECTED_TRACE_END_M, EXPECTED_TRACE_START_M
from server.grid_store import GridStore
from server.main import create_app


@pytest.fixture(scope="module")
def client():
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_health_reports_the_loaded_grid(client):
    response = client.get("/health")
    assert response.status_code == 200, client.app.state.grids.detail
    body = response.json()
    assert body["status"] == "ok"
    assert body["acceptance_passed"] is True
    assert body["grid_shape"] == [813, 1186]
    assert body["cells_raised"] == 45553


def test_study_uses_the_processed_grid(client):
    response = client.get("/api/study")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Kunah Khad"
    assert body["shape"] == [813, 1186]
    assert body["cells_raised"] == 45553
    assert body["max_upstream_area_km2"] == pytest.approx(301.7303285031487, abs=0.1)
    assert body["cell_height_m"] == pytest.approx(30.800306087850423)
    assert body["cell_width_m"] == pytest.approx(26.340554277449503)
    assert body["bounds"]["south"] < HAMIRPUR_LAT < body["bounds"]["north"]
    assert "Not a flood forecast." in body["statements"][0]
    assert "Copernicus WorldDEM-30" in body["citation"]


def test_filled_mask_is_the_precomputed_png(client):
    response = client.get("/api/filled-mask")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/png")
    assert response.content.startswith(b"\x89PNG")


def test_non_numeric_coordinates_are_rejected(client):
    cases = [
        {"latitude": "31.7", "longitude": 76.5},
        {"latitude": 31.7, "longitude": None},
        {"latitude": True, "longitude": 76.5},
        {"latitude": 31.7},
        {},
        [],
    ]
    for payload in cases:
        response = client.post("/api/trace", json=payload)
        assert response.status_code == 400, payload
        assert response.json() == {"error": "invalid_coordinates"}


def test_malformed_json_is_rejected(client):
    response = client.post(
        "/api/trace",
        content=b"not-json",
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_coordinates"


def test_geographic_range_is_rejected(client):
    response = client.post("/api/trace", json={"latitude": 100, "longitude": 76.5})
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_coordinates"


def test_point_outside_the_window_returns_an_empty_path(client):
    bounds = client.get("/api/study").json()["bounds"]
    response = client.post(
        "/api/trace",
        json={"latitude": bounds["north"] + 0.01, "longitude": (bounds["west"] + bounds["east"]) / 2},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "outside_study_area"
    assert body["path"]["coordinates"] == []
    assert "vertices" not in body
    assert body["bounds"]["north"] == bounds["north"]


def test_known_hillside_trace_matches_the_feasibility_run(client, monkeypatch):
    def refuse_recompute(*_args, **_kwargs):
        raise AssertionError("the request recomputed the hydrology grid")

    monkeypatch.setattr(sys.modules["hydrology.condition"], "priority_flood", refuse_recompute)
    monkeypatch.setattr(sys.modules["hydrology.d8"], "d8", refuse_recompute)
    monkeypatch.setattr(sys.modules["hydrology.study"], "run_study", refuse_recompute)

    response = client.post(
        "/api/trace",
        json={"latitude": HILLSIDE_LAT, "longitude": HILLSIDE_LON},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["cell_count"] == EXPECTED_TRACE_CELLS
    assert body["end_elevation_m"] == pytest.approx(EXPECTED_TRACE_END_M, abs=0.01)
    assert body["start_elevation_m"] == pytest.approx(EXPECTED_TRACE_START_M, abs=0.01)
    assert body["reached_outlet"] is True
    assert body["end_reason"] == "outlet"
    assert body["snapped_cell"]["snap_distance_m"] == pytest.approx(0.0, abs=1e-6)
    assert len(body["path"]["coordinates"]) == body["cell_count"]
    assert len(body["vertices"]) == body["cell_count"]
    assert body["path"]["coordinates"][0] == [
        body["vertices"][0]["longitude"],
        body["vertices"][0]["latitude"],
    ]
    assert body["vertices"][-1]["distance_from_start_m"] == pytest.approx(body["path_length_m"])
    assert body["modified_cell_count"] == sum(1 for vertex in body["vertices"] if vertex["modified"])
    assert body["modified_cell_count"] > 0
    assert body["max_lift_on_path_m"] == max(vertex["lift_m"] for vertex in body["vertices"])

    study = client.get("/api/study").json()
    first, last = body["vertices"][0], body["vertices"][-1]
    straight_m = math.hypot(
        (last["row"] - first["row"]) * study["cell_height_m"],
        (last["col"] - first["col"]) * study["cell_width_m"],
    )
    assert body["path_length_m"] > straight_m + 1000
    for earlier, later in zip(body["vertices"], body["vertices"][1:]):
        assert abs(later["row"] - earlier["row"]) <= 1
        assert abs(later["col"] - earlier["col"]) <= 1
        assert (later["row"], later["col"]) != (earlier["row"], earlier["col"])


def test_hamirpur_snaps_to_the_dem_cell(client):
    response = client.post(
        "/api/trace",
        json={"latitude": HAMIRPUR_LAT, "longitude": HAMIRPUR_LON},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["start_elevation_m"] == pytest.approx(765.8541870117188, abs=1e-4)
    assert 0 < body["snapped_cell"]["snap_distance_m"] < 25
    assert body["cell_count"] >= 1
    assert body["reached_outlet"] is True


def test_clicking_the_outlet_returns_one_cell(client):
    traced = client.post(
        "/api/trace",
        json={"latitude": HILLSIDE_LAT, "longitude": HILLSIDE_LON},
    ).json()
    outlet = traced["vertices"][-1]
    response = client.post(
        "/api/trace",
        json={"latitude": outlet["latitude"], "longitude": outlet["longitude"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["cell_count"] == 1
    assert body["path_length_m"] == 0
    assert body["end_reason"] == "outlet"
    assert body["reached_outlet"] is True
    assert body["end_elevation_m"] == pytest.approx(EXPECTED_TRACE_END_M, abs=0.01)
    assert "no downhill neighbour" in body["note"]


def test_missing_grid_does_not_serve_a_path(tmp_path):
    app = create_app(tmp_path)
    with TestClient(app) as test_client:
        health = test_client.get("/health")
        assert health.status_code == 503
        assert health.json()["error"] == "grid_not_loaded"
        traced = test_client.post("/api/trace", json={"latitude": HILLSIDE_LAT, "longitude": HILLSIDE_LON})
        assert traced.status_code == 503
        assert traced.json() == {"error": "grid_not_loaded"}
        assert test_client.get("/api/study").status_code == 503


def _memory_store(receiver, elevation) -> GridStore:
    store = GridStore()
    store.ready = True
    store.detail = ""
    store.elevation = elevation
    store.lift = np.zeros(elevation.shape, dtype=np.float32)
    store.flow = receiver
    store.upstream = np.ones(elevation.shape, dtype=np.uint32)
    store.origin_lat = 32.0
    store.origin_lon = 76.0
    store.row0 = 0
    store.col0 = 0
    store.south = 31.9
    store.north = 32.0
    store.west = 76.0
    store.east = 76.1
    store.dy = 30.8
    store.dx = 26.34
    store.cell_area_m2 = store.dy * store.dx
    store.cells_raised = 0
    return store


def test_api_rejects_a_cell_with_no_elevation():
    store = _memory_store(np.array([[-1]], dtype=np.int8), np.array([[np.nan]]))
    app = create_app(store=store)
    latitude = cell_latitude(32.0, 0, 0)
    longitude = cell_longitude(76.0, 0, 0)
    with TestClient(app) as test_client:
        response = test_client.post("/api/trace", json={"latitude": latitude, "longitude": longitude})
    assert response.status_code == 422
    assert response.json() == {"error": "missing_elevation"}


def test_api_reports_a_path_that_cannot_reach_an_outlet():
    receiver = np.array([[4, 3]], dtype=np.int8)
    elevation = np.array([[5.0, 4.0]])
    store = _memory_store(receiver, elevation)
    app = create_app(store=store)
    latitude = cell_latitude(32.0, 0, 0)
    longitude = cell_longitude(76.0, 0, 0)
    with TestClient(app) as test_client:
        response = test_client.post("/api/trace", json={"latitude": latitude, "longitude": longitude})
    assert response.status_code == 200
    body = response.json()
    assert body["end_reason"] == "cycle"
    assert body["reached_outlet"] is False
    assert body["cell_count"] == 2
    assert "not extended" in body["note"]
