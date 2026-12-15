"""Run the locked Kunah window: read, condition, point, accumulate, trace."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from hydrology.condition import lift_metres, modified_mask, priority_flood
from hydrology.constants import (
    EPSILON_M,
    HAMIRPUR_LAT,
    HAMIRPUR_LON,
    HILLSIDE_LAT,
    HILLSIDE_LON,
)
from hydrology.d8 import accumulate, d8, trace_from
from hydrology.grid import cell_metres, load_dem_window, lonlat_to_rc

REPO = Path(__file__).resolve().parents[1]
DEM_PATH = REPO / "feasibility" / "data" / "copernicus_glo30_N31_E076.tif"

# Acceptance figures from the conditioned feasibility run and the architecture.
EXPECTED_SHAPE = (813, 1186)
EXPECTED_RAISED = 45553
EXPECTED_HAMIRPUR_M = 765.8541870117188
HAMIRPUR_TOLERANCE_M = 0.1
EXPECTED_MAX_AREA_KM2 = 301.7303285031487
AREA_TOLERANCE_KM2 = 0.1
EXPECTED_TRACE_END_M = 451.5
TRACE_END_TOLERANCE_M = 0.01
MIN_TRACE_CELLS = 1000
# Fingerprint of the same path and the same fills, from metrics_conditioned.json.
EXPECTED_TRACE_CELLS = 1453
EXPECTED_TRACE_START_M = 965.8552856445312
EXPECTED_LIFT_MEDIAN_M = 1.4628574218747872
EXPECTED_LIFT_P95_M = 18.09151708984319
EXPECTED_LIFT_MAX_M = 62.42867773437479


@dataclass
class StudyGrid:
    elevation: np.ndarray
    filled: np.ndarray
    lift: np.ndarray
    raised: np.ndarray
    receiver: np.ndarray
    upstream_cells: np.ndarray
    window: dict
    dy: float
    dx: float
    cell_area_m2: float
    latitude_deg: float
    hamirpur_m: float
    hamirpur_rc: tuple[int, int]
    max_upstream_area_km2: float
    trace: list[tuple[int, int]]
    trace_start_m: float
    trace_end_m: float
    lift_median_m: float
    lift_p95_m: float
    lift_max_m: float


def prepare_elevation(z: np.ndarray) -> np.ndarray:
    """Copy the window and clear the Copernicus void sentinel, as the study did."""
    surface = np.array(z, dtype=np.float64, copy=True)
    surface[surface < -1000] = np.nan
    return surface


def process_window(z: np.ndarray, dy: float, dx: float) -> dict:
    """Condition one elevation grid and build pointers, counts, and the lift mask."""
    elevation = prepare_elevation(z)
    filled = priority_flood(elevation, EPSILON_M)
    raised = modified_mask(elevation, filled)
    lift = lift_metres(elevation, filled, raised)
    flow = d8(filled, dy, dx)
    upstream = accumulate(flow["receiver"], np.isfinite(elevation))
    return {
        "elevation": elevation,
        "filled": filled,
        "lift": lift,
        "raised": raised,
        "receiver": flow["receiver"],
        "upstream_cells": upstream,
        "flow": flow,
    }


def run_study(dem_path: Path | None = None) -> StudyGrid:
    path = DEM_PATH if dem_path is None else dem_path
    window = load_dem_window(path)
    dy, dx, cell_area, lat0 = cell_metres(window)
    processed = process_window(window["z"], dy, dx)
    elevation = processed["elevation"]
    hr, hc = lonlat_to_rc(window, HAMIRPUR_LON, HAMIRPUR_LAT)
    if not (0 <= hr < elevation.shape[0] and 0 <= hc < elevation.shape[1]):
        raise RuntimeError(f"Hamirpur snaps outside the window at {(hr, hc)}")
    sr, sc = lonlat_to_rc(window, HILLSIDE_LON, HILLSIDE_LAT)
    if not (0 <= sr < elevation.shape[0] and 0 <= sc < elevation.shape[1]):
        raise RuntimeError(f"hillside start snaps outside the window at {(sr, sc)}")
    trace = trace_from(processed["receiver"], sr, sc)
    area = processed["upstream_cells"] * cell_area / 1e6
    raised_lift = processed["lift"][processed["raised"]]
    return StudyGrid(
        elevation=elevation,
        filled=processed["filled"],
        lift=processed["lift"],
        raised=processed["raised"],
        receiver=processed["receiver"],
        upstream_cells=processed["upstream_cells"],
        window=window,
        dy=dy,
        dx=dx,
        cell_area_m2=cell_area,
        latitude_deg=lat0,
        hamirpur_m=float(elevation[hr, hc]),
        hamirpur_rc=(hr, hc),
        max_upstream_area_km2=float(np.nanmax(area)),
        trace=trace,
        trace_start_m=float(elevation[trace[0]]),
        trace_end_m=float(elevation[trace[-1]]),
        lift_median_m=float(np.median(raised_lift)),
        lift_p95_m=float(np.percentile(raised_lift, 95)),
        lift_max_m=float(np.max(raised_lift)),
    )


def acceptance_failures(grid: StudyGrid) -> list[str]:
    """Differences from the published feasibility result. Empty means the run matches."""
    failures: list[str] = []
    shape = grid.elevation.shape
    if shape != EXPECTED_SHAPE:
        failures.append(f"window shape {shape[0]} × {shape[1]}, expected {EXPECTED_SHAPE[0]} × {EXPECTED_SHAPE[1]}")
    if abs(grid.hamirpur_m - EXPECTED_HAMIRPUR_M) > HAMIRPUR_TOLERANCE_M:
        failures.append(
            f"Hamirpur elevation {grid.hamirpur_m:.6f} m, expected {EXPECTED_HAMIRPUR_M:.6f} m "
            f"within {HAMIRPUR_TOLERANCE_M} m"
        )
    raised = int(grid.raised.sum())
    if raised != EXPECTED_RAISED:
        failures.append(f"raised cells {raised}, expected {EXPECTED_RAISED}")
    if abs(grid.max_upstream_area_km2 - EXPECTED_MAX_AREA_KM2) > AREA_TOLERANCE_KM2:
        failures.append(
            f"largest upstream area {grid.max_upstream_area_km2:.6f} km², "
            f"expected {EXPECTED_MAX_AREA_KM2:.6f} km² within {AREA_TOLERANCE_KM2} km²"
        )
    if abs(grid.trace_end_m - EXPECTED_TRACE_END_M) > TRACE_END_TOLERANCE_M:
        failures.append(
            f"hillside trace ends at {grid.trace_end_m:.6f} m, expected {EXPECTED_TRACE_END_M} m"
        )
    if len(grid.trace) <= MIN_TRACE_CELLS:
        failures.append(f"hillside trace has {len(grid.trace)} cells, expected more than {MIN_TRACE_CELLS}")
    # The outlet check alone is weak: many paths end at the window minimum.
    # The published path from this coordinate is 1,453 cells starting at 965.855 m.
    if len(grid.trace) != EXPECTED_TRACE_CELLS:
        failures.append(
            f"hillside trace length {len(grid.trace)} cells, feasibility report {EXPECTED_TRACE_CELLS}"
        )
    if abs(grid.trace_start_m - EXPECTED_TRACE_START_M) > 0.01:
        failures.append(
            f"hillside start elevation {grid.trace_start_m:.6f} m, "
            f"feasibility report {EXPECTED_TRACE_START_M:.6f} m"
        )
    if abs(grid.lift_median_m - EXPECTED_LIFT_MEDIAN_M) > 1e-3:
        failures.append(
            f"median lift of raised cells {grid.lift_median_m:.6f} m, "
            f"feasibility report {EXPECTED_LIFT_MEDIAN_M:.6f} m"
        )
    if abs(grid.lift_max_m - EXPECTED_LIFT_MAX_M) > 1e-3:
        failures.append(
            f"maximum lift {grid.lift_max_m:.6f} m, feasibility report {EXPECTED_LIFT_MAX_M:.6f} m"
        )
    if abs(grid.lift_p95_m - EXPECTED_LIFT_P95_M) > 1e-3:
        failures.append(
            f"95th percentile lift {grid.lift_p95_m:.6f} m, feasibility report {EXPECTED_LIFT_P95_M:.6f} m"
        )
    codes = grid.receiver
    if int(codes.min()) < -1 or int(codes.max()) > 7:
        failures.append(f"receiver codes outside -1..7 (min {int(codes.min())}, max {int(codes.max())})")
    return failures
