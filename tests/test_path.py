"""Path geometry on small arrays. These arrays are not the Kunah grid."""

import math

import numpy as np

from hydrology.grid import cell_centers
from hydrology.path import cell_latitude, cell_longitude, describe_path


DY = 30.8
DX = 26.34


def _describe(receiver, elevation, lift=None, upstream=None, row=0, col=0, limit=20000):
    if lift is None:
        lift = np.zeros(elevation.shape)
    if upstream is None:
        upstream = np.ones(elevation.shape)
    return describe_path(
        receiver,
        elevation,
        lift,
        upstream,
        origin_lat=32.0,
        origin_lon=76.0,
        row0=0,
        col0=0,
        dy=DY,
        dx=DX,
        cell_area_m2=DY * DX,
        row=row,
        col=col,
        request_latitude=cell_latitude(32.0, 0, row),
        request_longitude=cell_longitude(76.0, 0, col),
        limit=limit,
    )


def test_cell_centres_match_the_dem_reader():
    meta = {
        "origin_lon": 76.0,
        "origin_lat": 32.0,
        "row0": 767,
        "col0": 1282,
        "z": np.zeros((3, 4)),
    }
    lat, lon = cell_centers(meta)
    assert cell_latitude(32.0, 767, 2) == lat[2]
    assert cell_longitude(76.0, 1282, 3) == lon[3]


def test_path_length_is_the_sum_of_d8_steps():
    receiver = np.array([[4, 6], [-1, -1]], dtype=np.int8)
    # (0,0) east to (0,1), then south to (1,1).
    receiver[0, 1] = 6
    elevation = np.array([[9.0, 8.0], [7.0, 5.0]])
    body = _describe(receiver, elevation)
    assert body["end_reason"] == "outlet"
    assert body["reached_outlet"] is True
    assert body["path_length_m"] == DX + DY
    straight = math.hypot(DY, DX)
    assert body["path_length_m"] > straight
    assert body["vertices"][-1]["distance_from_start_m"] == body["path_length_m"]
    assert [step["elevation_m"] for step in body["vertices"]] == [9.0, 8.0, 5.0]


def test_diagonal_step_uses_the_ground_hypotenuse():
    receiver = np.array([[7, -1], [-1, -1]], dtype=np.int8)
    elevation = np.array([[4.0, 3.0], [2.0, 1.0]])
    body = _describe(receiver, elevation)
    assert body["cell_count"] == 2
    assert body["path_length_m"] == math.hypot(DY, DX)


def test_cycle_does_not_count_as_an_outlet():
    receiver = np.array([[4, 3]], dtype=np.int8)
    elevation = np.array([[5.0, 4.0]])
    body = _describe(receiver, elevation)
    assert body["end_reason"] == "cycle"
    assert body["reached_outlet"] is False
    assert body["cell_count"] == 2
    assert body["note"]


def test_step_limit_stops_without_inventing_the_rest():
    receiver = np.array([[4, 4, -1]], dtype=np.int8)
    elevation = np.array([[3.0, 2.0, 1.0]])
    body = _describe(receiver, elevation, limit=2)
    assert body["end_reason"] == "step_limit"
    assert body["reached_outlet"] is False
    assert body["cell_count"] == 2
    assert body["end_elevation_m"] == 2.0


def test_pointer_that_leaves_the_grid_is_not_an_outlet():
    receiver = np.array([[1]], dtype=np.int8)
    elevation = np.array([[8.0]])
    body = _describe(receiver, elevation)
    assert body["end_reason"] == "left_window"
    assert body["reached_outlet"] is False
    assert body["cell_count"] == 1


def test_selected_cell_with_no_elevation_is_rejected():
    receiver = np.array([[-1]], dtype=np.int8)
    elevation = np.array([[np.nan]])
    body = _describe(receiver, elevation)
    assert body == {"error": "missing_elevation"}


def test_missing_elevation_stops_the_path_at_the_hole():
    receiver = np.array([[6], [6], [-1]], dtype=np.int8)
    elevation = np.array([[10.0], [np.nan], [1.0]])
    body = _describe(receiver, elevation)
    assert body["end_reason"] == "missing_elevation"
    assert body["reached_outlet"] is False
    assert body["cell_count"] == 1
    assert body["end_elevation_m"] == 10.0
    assert body["vertices"][0]["row"] == 0


def test_modified_cells_are_the_ones_with_lift():
    receiver = np.array([[4, -1]], dtype=np.int8)
    elevation = np.array([[20.0, 10.0]])
    lift = np.array([[2.5, 0.0]])
    body = _describe(receiver, elevation, lift=lift)
    assert body["modified_cell_count"] == 1
    assert body["vertices"][0]["modified"] is True
    assert body["vertices"][0]["lift_m"] == 2.5
    assert body["vertices"][0]["conditioned_elevation_m"] == 22.5
    assert body["vertices"][1]["modified"] is False
    assert body["max_lift_on_path_m"] == 2.5


def test_one_cell_outlet_reports_no_downhill_neighbour():
    receiver = np.array([[-1]], dtype=np.int8)
    elevation = np.array([[451.5]])
    body = _describe(receiver, elevation)
    assert body["end_reason"] == "outlet"
    assert body["reached_outlet"] is True
    assert body["cell_count"] == 1
    assert body["path_length_m"] == 0.0
    assert "no downhill neighbour" in body["note"]
