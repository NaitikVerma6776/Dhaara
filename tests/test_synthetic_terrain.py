"""Small arrays. These are not claims about real geography."""

import numpy as np

from hydrology.condition import modified_mask, priority_flood
from hydrology.constants import BASIN, EPSILON_M, PAD
from hydrology.d8 import accumulate, d8, trace_from
from hydrology.grid import cell_centers, cell_metres, lonlat_to_rc
from hydrology.study import process_window


DY = 30.8
DX = 26.34


def test_southeast_plane_drains_to_the_low_corner():
    rows, cols = 5, 5
    rr, cc = np.mgrid[0:rows, 0:cols]
    z = -100.0 * rr - 100.0 * cc
    flow = d8(z, DY, DX)
    receiver = flow["receiver"]
    for r in range(rows - 1):
        for c in range(cols - 1):
            assert int(receiver[r, c]) == 7
    acc = accumulate(receiver, np.isfinite(z))
    assert acc[0, 0] == 1
    assert acc[4, 4] == rows * cols
    assert acc[4, 4] > acc[2, 2] > acc[0, 0]
    path = trace_from(receiver, 0, 0)
    assert path[-1] == (4, 4)


def test_ridge_keeps_the_two_sides_apart():
    rows, cols = 7, 5
    z = np.empty((rows, cols), dtype=np.float64)
    base = np.array([0.0, 20.0, 50.0, 20.0, 0.0])
    for r in range(rows):
        z[r, :] = base - 0.05 * r
    receiver = d8(z, DY, DX)["receiver"]
    west = trace_from(receiver, 3, 1)
    east = trace_from(receiver, 3, 3)
    assert all(c <= 1 for _, c in west)
    assert all(c >= 3 for _, c in east)
    assert west[-1] != east[-1]


def test_one_cell_pit_stops_unfilled_d8_and_drains_after_the_flood():
    z = np.full((5, 5), 10.0)
    z[2, 2] = 0.0
    unfilled = d8(z, DY, DX)["receiver"]
    assert int(unfilled[2, 2]) == -1
    assert trace_from(unfilled, 2, 2) == [(2, 2)]

    filled = priority_flood(z)
    assert abs(filled[2, 2] - (10.0 + 2 * EPSILON_M)) < 1e-9
    raised = modified_mask(z, filled)
    assert raised[2, 2]
    assert not raised[0, 0]
    conditioned = d8(filled, DY, DX)["receiver"]
    path = trace_from(conditioned, 2, 2)
    assert len(path) > 1
    assert path[-1] != (2, 2)
    assert path[-1][0] in (0, 4) or path[-1][1] in (0, 4)


def test_equal_heights_do_not_flow_until_conditioned():
    z = np.array(
        [
            [0.0, 0.0, 0.0, 0.0, 0.0],
            [1.0, 5.0, 5.0, 5.0, 1.0],
            [1.0, 5.0, 5.0, 5.0, 1.0],
            [1.0, 5.0, 5.0, 5.0, 1.0],
            [1.0, 1.0, 1.0, 1.0, 1.0],
        ]
    )
    unfilled = d8(z, DY, DX)["receiver"]
    assert int(unfilled[2, 2]) == -1
    processed = process_window(z, DY, DX)
    path = trace_from(processed["receiver"], 2, 2)
    assert len(path) > 1
    assert processed["raised"][2, 2]
    end_r, end_c = path[-1]
    assert z[end_r, end_c] < 5.0


def test_nan_hole_stops_the_trace():
    z = np.full((6, 3), 100.0)
    z[:, 1] = np.array([10.0, 8.0, 6.0, 4.0, 2.0, 0.0])
    z[3, 1] = np.nan
    receiver = d8(z, DY, DX)["receiver"]
    path = trace_from(receiver, 0, 1)
    assert path == [(0, 1), (1, 1), (2, 1)]
    assert (3, 1) not in path
    assert (4, 1) not in path


def test_channel_accumulation_counts_every_upstream_cell():
    z = np.array([[3.0], [2.0], [1.0], [0.0]])
    receiver = d8(z, DY, DX)["receiver"]
    acc = accumulate(receiver, np.isfinite(z))
    assert np.array_equal(acc[:, 0], np.array([1.0, 2.0, 3.0, 4.0]))


def test_window_metre_scale_matches_the_study():
    meta = {"south": BASIN["south"] - PAD, "north": BASIN["north"] + PAD}
    dy, dx, area, _lat0 = cell_metres(meta)
    assert abs(dy - 30.8003) < 5e-5
    assert abs(dx - 26.3406) < 5e-5
    assert abs(area - dy * dx) < 1e-9


def test_cell_centre_round_trip():
    meta = {
        "origin_lon": 76.0,
        "origin_lat": 32.0,
        "row0": 10,
        "col0": 20,
        "z": np.zeros((4, 5)),
    }
    lat, lon = cell_centers(meta)
    row, col = lonlat_to_rc(meta, float(lon[3]), float(lat[2]))
    assert (row, col) == (2, 3)
