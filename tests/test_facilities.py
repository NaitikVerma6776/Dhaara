"""Hydrological connectivity of mapped facilities on synthetic D8 grids.

Expected meeting cells are written out below. They are not taken from the
function under test, and they are not the nearest cell in a straight line.
"""

import json

import numpy as np
import pytest

from hydrology.d8 import trace_from
from hydrology.facilities import index_facilities, parse_osm_facilities
from hydrology.facilities import DEFAULT_OSM_PATH
from hydrology.path import cell_latitude, cell_longitude
from server.grid_store import GridStore
from server.main import create_app
from fastapi.testclient import TestClient

ORIGIN_LAT = 32.0
ORIGIN_LON = 76.0
DY = 30.0
DX = 10.0


def _centre(row: int, col: int) -> tuple[float, float]:
    return cell_latitude(ORIGIN_LAT, 0, row), cell_longitude(ORIGIN_LON, 0, col)


def _node(osm_id: int, amenity: str, row: int, col: int, name: str | None, source: str | None = None) -> dict:
    latitude, longitude = _centre(row, col)
    tags = {"amenity": amenity}
    if name is not None:
        tags["name"] = name
    if source is not None:
        tags["source"] = source
    return {"type": "node", "id": osm_id, "lat": latitude, "lon": longitude, "tags": tags}


def _grid() -> tuple[np.ndarray, np.ndarray]:
    """West channel in column 1. East channel in column 4. Column 2 drains east.

    South is increasing row. Direction 6 is south, 4 is east, -1 is an outlet.
    """
    receiver = np.full((5, 6), -1, dtype=np.int8)
    for row in range(4):
        receiver[row, 1] = 6
        receiver[row, 4] = 6
    receiver[0, 0] = 6
    receiver[1, 0] = 4
    receiver[1, 2] = 4
    receiver[1, 3] = 4
    receiver[2, 0] = 4
    elevation = np.full((5, 6), 100.0)
    elevation[2, 0] = np.nan
    return receiver, elevation


def _catalog():
    receiver, elevation = _grid()
    latitude, longitude = _centre(0, 0)
    outside_lat = ORIGIN_LAT + 0.1
    document = {
        "elements": [
            _node(1, "school", 0, 0, "Branch School"),
            _node(2, "clinic", 1, 0, "Join Clinic", "Local Knowledge"),
            _node(3, "hospital", 2, 1, "On Path Hospital"),
            _node(4, "college", 1, 2, "Near College"),
            _node(5, "hospital", 0, 4, "Ridge Hospital"),
            _node(6, "school", 2, 0, "Hole School"),
            _node(7, "school", 3, 1, None),
            {
                "type": "node",
                "id": 8,
                "lat": outside_lat,
                "lon": longitude,
                "tags": {"amenity": "clinic", "name": "Outside Clinic"},
            },
            _node(9, "school", 4, 5, "Duplicate School"),
            _node(9, "school", 4, 4, "Duplicate School Again"),
            _node(10, "doctors", 0, 5, "Elsewhere Doctors"),
        ]
    }
    geo = {"origin_lat": ORIGIN_LAT, "origin_lon": ORIGIN_LON, "row0": 0, "col0": 0}
    return index_facilities(parse_osm_facilities(document), receiver, elevation, geo), receiver


def _path_vertices() -> list[dict]:
    """Selected path down column 1. Distances are south steps of 30 m, not diagonals."""
    vertices = []
    for index, row in enumerate(range(5)):
        latitude, longitude = _centre(row, 1)
        vertices.append(
            {
                "row": row,
                "col": 1,
                "latitude": latitude,
                "longitude": longitude,
                "distance_from_start_m": index * DY,
            }
        )
    return vertices


def test_direct_tributary_meets_the_path_at_the_confluence():
    catalog, receiver = _catalog()
    connected = {item["osm_id"]: item for item in catalog.connected_to(_path_vertices())}
    clinic = connected[2]
    assert clinic["name"] == "Join Clinic"
    assert clinic["category"] == "clinic"
    assert clinic["source"] == "openstreetmap"
    assert clinic["osm_source"] == "Local Knowledge"
    assert clinic["verified"] is False
    assert (clinic["meeting_row"], clinic["meeting_col"]) == (1, 1)
    assert clinic["distance_along_path_m"] == DY
    chain = trace_from(receiver, 1, 0)
    assert (1, 1) in chain
    assert (0, 1) not in chain


def test_two_facilities_on_one_tributary_share_the_meeting_cell():
    catalog, _receiver = _catalog()
    connected = [item for item in catalog.connected_to(_path_vertices()) if item["osm_id"] in (1, 2)]
    assert [item["name"] for item in connected] == ["Branch School", "Join Clinic"]
    assert {(item["meeting_row"], item["meeting_col"]) for item in connected} == {(1, 1)}
    assert {item["distance_along_path_m"] for item in connected} == {DY}


def test_facility_on_the_path_meets_at_its_own_cell():
    catalog, _receiver = _catalog()
    hospital = next(item for item in catalog.connected_to(_path_vertices()) if item["osm_id"] == 3)
    assert (hospital["meeting_row"], hospital["meeting_col"]) == (2, 1)
    assert hospital["distance_along_path_m"] == 2 * DY


def test_nearby_facility_that_drains_east_is_not_connected():
    catalog, receiver = _catalog()
    connected_ids = {item["osm_id"] for item in catalog.connected_to(_path_vertices())}
    assert 4 not in connected_ids
    near = next(place for place in catalog.places if place["osm_id"] == 4)
    assert near["trace_status"] == "traced"
    assert (near["row"], near["col"]) == (1, 2)
    east_chain = trace_from(receiver, 1, 2)
    assert (1, 1) not in east_chain
    assert (1, 2) in east_chain


def test_opposite_side_of_the_ridge_is_not_connected():
    catalog, receiver = _catalog()
    connected_ids = {item["osm_id"] for item in catalog.connected_to(_path_vertices())}
    assert 5 not in connected_ids
    ridge = next(place for place in catalog.places if place["osm_id"] == 5)
    assert (ridge["row"], ridge["col"]) == (0, 4)
    assert set(trace_from(receiver, 0, 4)).isdisjoint({(row, 1) for row in range(5)})


def test_missing_elevation_does_not_connect_or_cross_the_hole():
    catalog, _receiver = _catalog()
    hole = next(place for place in catalog.places if place["osm_id"] == 6)
    assert hole["trace_status"] == "missing_elevation"
    assert hole["cells"] == []
    assert 6 not in {item["osm_id"] for item in catalog.connected_to(_path_vertices())}


def test_published_chain_follows_the_stored_cells_and_invents_nothing():
    catalog, receiver = _catalog()
    features = {feature["properties"]["osm_id"]: feature for feature in catalog.geojson()["features"]}
    clinic = features[2]["properties"]
    stored = [(row, col) for row, col in trace_from(receiver, 1, 0)]
    assert clinic["drainage_path"] == [
        [cell_longitude(ORIGIN_LON, 0, col), cell_latitude(ORIGIN_LAT, 0, row)] for row, col in stored
    ]
    assert features[6]["properties"]["drainage_path"] == []
    assert features[8]["properties"]["drainage_path"] == []


def test_facility_outside_the_grid_is_kept_and_not_connected():
    catalog, _receiver = _catalog()
    outside = next(place for place in catalog.places if place["osm_id"] == 8)
    assert outside["trace_status"] == "outside_study_area"
    assert outside["row"] is None
    assert outside["cells"] == []
    feature = next(
        feature
        for feature in catalog.geojson()["features"]
        if feature["properties"]["osm_id"] == 8
    )
    assert feature["properties"]["in_window"] is False
    assert feature["properties"]["name"] == "Outside Clinic"
    assert 8 not in {item["osm_id"] for item in catalog.connected_to(_path_vertices())}


def test_missing_name_is_preserved_and_duplicate_ids_are_not_counted_twice():
    catalog, _receiver = _catalog()
    unnamed = next(item for item in catalog.connected_to(_path_vertices()) if item["osm_id"] == 7)
    assert unnamed["name"] is None
    assert unnamed["category"] == "school"
    assert (unnamed["meeting_row"], unnamed["meeting_col"]) == (3, 1)
    assert unnamed["distance_along_path_m"] == 3 * DY
    duplicates = [place for place in catalog.places if place["osm_id"] == 9]
    assert len(duplicates) == 1
    assert duplicates[0]["name"] == "Duplicate School"
    assert catalog.counts()["doctors"] == 1
    names = [item["name"] for item in catalog.connected_to(_path_vertices())]
    assert names == ["Branch School", "Join Clinic", "On Path Hospital", None]


def test_way_without_geometry_is_not_given_a_coordinate():
    document = {
        "elements": [
            {"type": "way", "id": 15, "tags": {"amenity": "hospital", "name": "Unlocated"}, "nodes": [1, 2, 1]}
        ]
    }
    parsed = parse_osm_facilities(document)
    assert parsed[0]["latitude"] is None
    assert parsed[0]["longitude"] is None
    receiver = np.array([[-1]], dtype=np.int8)
    elevation = np.array([[1.0]])
    catalog = index_facilities(
        parsed,
        receiver,
        elevation,
        {"origin_lat": ORIGIN_LAT, "origin_lon": ORIGIN_LON, "row0": 0, "col0": 0},
    )
    assert catalog.places == []


def test_extract_keeps_every_mapped_place_and_its_category():
    document = json.loads(DEFAULT_OSM_PATH.read_text(encoding="utf-8"))
    parsed = parse_osm_facilities(document)
    assert len(parsed) == 42
    counts: dict[str, int] = {}
    for place in parsed:
        counts[place["amenity"]] = counts.get(place["amenity"], 0) + 1
        assert place["verified"] is False
        assert place["source"] == "openstreetmap"
        assert place["category"] == place["amenity"]
        assert place["latitude"] is not None
    assert counts == {"hospital": 27, "clinic": 9, "school": 3, "college": 3}
    boys = next(place for place in parsed if place["osm_id"] == 1804370617)
    assert boys["name"] == "Govt. Boys School"
    assert boys["latitude"] == pytest.approx(31.6877112)
    assert boys["longitude"] == pytest.approx(76.5202052)
    college = next(place for place in parsed if place["osm_id"] == 169271300)
    assert college["osm_type"] == "way"
    assert college["name"] == "NSCBM Govt. College Hamirpur"
    assert college["latitude"] == pytest.approx(31.701708527777775)
    assert college["longitude"] == pytest.approx(76.52064057222222)
    sharma = [place for place in parsed if place["name"] == "Sharma Clinic"]
    assert len(sharma) == 2
    assert sharma[0]["latitude"] != sharma[1]["latitude"]
    close_pair = {1804370616, 7007258656}
    assert close_pair <= {place["osm_id"] for place in parsed}
    assert all(place["name"] is not None for place in parsed)


def test_live_trace_matches_an_independent_walk():
    app = create_app()
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200, client.app.state.grids.detail
        facilities = client.get("/api/facilities")
        assert facilities.status_code == 200
        body = facilities.json()
        assert body["counts"] == {"school": 3, "college": 3, "hospital": 27, "clinic": 9}
        assert body["verified"] is False
        assert body["source"] == "openstreetmap"
        assert len(body["features"]) == 42
        study = client.get("/api/study").json()
        assert study["facility_counts"] == body["counts"]

        store: GridStore = client.app.state.grids
        traced = client.post(
            "/api/trace",
            json={"latitude": 31.698194444444443, "longitude": 76.6048611111111},
        )
        assert traced.status_code == 200
        path = traced.json()
        assert len(path["connected_facilities"]) == 29
        connected_names = {item["name"] for item in path["connected_facilities"]}
        assert any(name and name.startswith("GSS School") for name in connected_names)
        assert not any(name and name.startswith("DAV School") for name in connected_names)
        _assert_connection_matches_walk(store, path, body["features"])

        hamirpur = client.post(
            "/api/trace",
            json={"latitude": 31.6848695, "longitude": 76.5254488},
        )
        assert hamirpur.status_code == 200
        _assert_connection_matches_walk(store, hamirpur.json(), body["features"])


def _assert_connection_matches_walk(store: GridStore, path: dict, features: list[dict]) -> None:
    path_cells = [(vertex["row"], vertex["col"]) for vertex in path["vertices"]]
    path_index = {cell: index for index, cell in enumerate(path_cells)}
    returned = {(item["osm_type"], item["osm_id"]): item for item in path["connected_facilities"]}
    assert len(returned) == len(path["connected_facilities"])
    for feature in features:
        props = feature["properties"]
        key = (props["osm_type"], props["osm_id"])
        if props["trace_status"] != "traced":
            assert key not in returned
            assert props["drainage_path"] == []
            continue
        chain = _clipped_chain(store, props_row(store, feature), props_col(store, feature))
        published = props["drainage_path"]
        assert len(published) == len(chain)
        for (lon, lat), (row, col) in zip(published, chain):
            assert lat == pytest.approx(cell_latitude(store.origin_lat, store.row0, row))
            assert lon == pytest.approx(cell_longitude(store.origin_lon, store.col0, col))
        shared = [cell for cell in chain if cell in path_index]
        if not shared:
            assert key not in returned
            continue
        meeting = min(shared, key=lambda cell: path_index[cell])
        item = returned[key]
        assert item["verified"] is False
        assert item["source"] == "openstreetmap"
        assert item["category"] == props["amenity"]
        assert item["name"] == props["name"]
        assert (item["meeting_row"], item["meeting_col"]) == meeting
        meeting_vertex = path["vertices"][path_index[meeting]]
        assert item["distance_along_path_m"] == meeting_vertex["distance_from_start_m"]
        assert [item["longitude"], item["latitude"]] == feature["geometry"]["coordinates"]


def _clipped_chain(store: GridStore, row: int, col: int) -> list[tuple[int, int]]:
    assert store.flow is not None and store.elevation is not None
    cells: list[tuple[int, int]] = []
    for cell_row, cell_col in trace_from(store.flow, row, col):
        if not np.isfinite(store.elevation[cell_row, cell_col]):
            break
        cells.append((int(cell_row), int(cell_col)))
    return cells


def props_row(store: GridStore, feature: dict) -> int:
    lon, lat = feature["geometry"]["coordinates"]
    row, _col = store.snap(lat, lon)
    return row


def props_col(store: GridStore, feature: dict) -> int:
    lon, lat = feature["geometry"]["coordinates"]
    _row, col = store.snap(lat, lon)
    return col
