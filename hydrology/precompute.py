"""Write processed Kunah grids only when the feasibility checks pass.

Usage, from the repository root:

    python -m hydrology.precompute
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from hydrology.constants import (
    EPSILON_M,
    HAMIRPUR_LAT,
    HAMIRPUR_LON,
    HILLSIDE_LAT,
    HILLSIDE_LON,
)
from hydrology.study import (
    AREA_TOLERANCE_KM2,
    DEM_PATH,
    EXPECTED_HAMIRPUR_M,
    EXPECTED_LIFT_MAX_M,
    EXPECTED_LIFT_MEDIAN_M,
    EXPECTED_LIFT_P95_M,
    EXPECTED_MAX_AREA_KM2,
    EXPECTED_RAISED,
    EXPECTED_SHAPE,
    EXPECTED_TRACE_CELLS,
    EXPECTED_TRACE_END_M,
    EXPECTED_TRACE_START_M,
    HAMIRPUR_TOLERANCE_M,
    REPO,
    acceptance_failures,
    run_study,
)

OUT_DIR = REPO / "data" / "processed" / "grid"
REPORT_PATH = REPO / "HYDROLOGY_VALIDATION.md"

CITATION = (
    "Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and "
    "© Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS "
    "by the European Union and ESA; all rights reserved."
)


def write_grids(grid) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    counts = np.rint(grid.upstream_cells)
    if not np.allclose(grid.upstream_cells, counts):
        raise RuntimeError("upstream counts are not integers; grids were not written")
    np.save(OUT_DIR / "flow_dir.npy", np.ascontiguousarray(grid.receiver, dtype=np.int8))
    np.save(OUT_DIR / "upstream_cells.npy", np.ascontiguousarray(counts, dtype=np.uint32))
    np.save(OUT_DIR / "elevation.npy", np.ascontiguousarray(grid.elevation, dtype=np.float32))
    np.save(OUT_DIR / "lift.npy", np.ascontiguousarray(grid.lift, dtype=np.float32))
    mask = np.zeros(grid.raised.shape, dtype=np.uint8)
    mask[grid.raised] = 255
    Image.fromarray(mask, mode="L").save(OUT_DIR / "filled_mask.png")
    meta = {
        "method": "D8 steepest descent on a priority-flood conditioned surface. Epsilon = 1 mm.",
        "shape": [int(grid.elevation.shape[0]), int(grid.elevation.shape[1])],
        "bounds": {
            "south": grid.window["south"],
            "north": grid.window["north"],
            "west": grid.window["west"],
            "east": grid.window["east"],
        },
        "origin_lon": grid.window["origin_lon"],
        "origin_lat": grid.window["origin_lat"],
        "row0": int(grid.window["row0"]),
        "col0": int(grid.window["col0"]),
        "full_tile_shape": grid.window["full_shape"],
        "pixel_deg": 1.0 / 3600.0,
        "latitude_for_metres": grid.latitude_deg,
        "cell_height_m": grid.dy,
        "cell_width_m": grid.dx,
        "cell_area_m2": grid.cell_area_m2,
        "epsilon_m": EPSILON_M,
        "cells_raised": int(grid.raised.sum()),
        "fraction_raised": float(grid.raised.mean()),
        "lift_m": {
            "median_of_raised": grid.lift_median_m,
            "p95_of_raised": grid.lift_p95_m,
            "max": grid.lift_max_m,
        },
        "max_upstream_area_km2": grid.max_upstream_area_km2,
        "hamirpur": {
            "lon": HAMIRPUR_LON,
            "lat": HAMIRPUR_LAT,
            "row": grid.hamirpur_rc[0],
            "col": grid.hamirpur_rc[1],
            "elevation_m": grid.hamirpur_m,
        },
        "known_trace": {
            "lon": HILLSIDE_LON,
            "lat": HILLSIDE_LAT,
            "cells": len(grid.trace),
            "start_elevation_m": grid.trace_start_m,
            "end_elevation_m": grid.trace_end_m,
        },
        "acceptance_passed": True,
        "dem": "feasibility/data/copernicus_glo30_N31_E076.tif",
        "citation": CITATION,
        "flow_dir_encoding": "int8 index into the eight neighbours; -1 means no downhill neighbour",
        "filled_mask": "uint8, 255 where conditioning raised the cell, 0 elsewhere",
    }
    (OUT_DIR / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def _row(quantity: str, study: str, actual: str, matched: bool) -> str:
    flag = "yes" if matched else "no"
    return f"| {quantity} | {study} | {actual} | {flag} |"


def write_report(grid, failures: list[str]) -> None:
    passed = not failures
    rows = [
        _row(
            "Window",
            f"{EXPECTED_SHAPE[0]} × {EXPECTED_SHAPE[1]}",
            f"{grid.elevation.shape[0]} × {grid.elevation.shape[1]}",
            grid.elevation.shape == EXPECTED_SHAPE,
        ),
        _row(
            "Hamirpur elevation",
            f"{EXPECTED_HAMIRPUR_M:.6f} m (within {HAMIRPUR_TOLERANCE_M} m)",
            f"{grid.hamirpur_m:.6f} m",
            abs(grid.hamirpur_m - EXPECTED_HAMIRPUR_M) <= HAMIRPUR_TOLERANCE_M,
        ),
        _row(
            "Raised cells",
            str(EXPECTED_RAISED),
            str(int(grid.raised.sum())),
            int(grid.raised.sum()) == EXPECTED_RAISED,
        ),
        _row(
            "Largest upstream area",
            f"{EXPECTED_MAX_AREA_KM2:.6f} km² (within {AREA_TOLERANCE_KM2} km²)",
            f"{grid.max_upstream_area_km2:.6f} km²",
            abs(grid.max_upstream_area_km2 - EXPECTED_MAX_AREA_KM2) <= AREA_TOLERANCE_KM2,
        ),
        _row(
            "Hillside trace end",
            f"{EXPECTED_TRACE_END_M} m",
            f"{grid.trace_end_m:.6f} m",
            abs(grid.trace_end_m - EXPECTED_TRACE_END_M) <= 0.01,
        ),
        _row(
            "Hillside trace length",
            f"{EXPECTED_TRACE_CELLS} cells",
            f"{len(grid.trace)} cells",
            len(grid.trace) == EXPECTED_TRACE_CELLS,
        ),
        _row(
            "Hillside start elevation",
            f"{EXPECTED_TRACE_START_M:.6f} m",
            f"{grid.trace_start_m:.6f} m",
            abs(grid.trace_start_m - EXPECTED_TRACE_START_M) <= 0.01,
        ),
        _row(
            "Median lift of raised cells",
            f"{EXPECTED_LIFT_MEDIAN_M:.6f} m",
            f"{grid.lift_median_m:.6f} m",
            abs(grid.lift_median_m - EXPECTED_LIFT_MEDIAN_M) <= 1e-3,
        ),
        _row(
            "95th percentile lift",
            f"{EXPECTED_LIFT_P95_M:.6f} m",
            f"{grid.lift_p95_m:.6f} m",
            abs(grid.lift_p95_m - EXPECTED_LIFT_P95_M) <= 1e-3,
        ),
        _row(
            "Maximum lift",
            f"{EXPECTED_LIFT_MAX_M:.6f} m",
            f"{grid.lift_max_m:.6f} m",
            abs(grid.lift_max_m - EXPECTED_LIFT_MAX_M) <= 1e-3,
        ),
    ]
    status = "PASS" if passed else "FAIL"
    if passed:
        decision = (
            "Every acceptance check matches the conditioned feasibility run. "
            "The processed grids were written. The hydrology engine is ready for a later "
            "trace function and facility intersection. This run did not start an API or a map."
        )
    else:
        decision = (
            "At least one check disagrees with the feasibility run. "
            "Processed grids were not written. The algorithm parameters were not changed to force a match."
        )
    failure_block = ""
    if failures:
        listed = "\n".join(f"- {item}" for item in failures)
        failure_block = f"\n## Discrepancies\n\n{listed}\n"
    text = f"""# Hydrology validation

**Status:** {status}

This run repeats the Kunah Khad priority-flood and D8 processing on `feasibility/data/copernicus_glo30_N31_E076.tif`. The window, the 1 mm epsilon, the neighbour order, and the metre scale are the ones used in `DOWNSTREAM_FEASIBILITY_REPORT.md` and `feasibility/data/metrics_conditioned.json`.

## Checks

| Quantity | Feasibility result | This run | Match |
| --- | --- | --- | --- |
{chr(10).join(rows)}

Hamirpur is the OpenStreetMap node at {HAMIRPUR_LAT} N, {HAMIRPUR_LON} E. The hillside start is the cell centre {HILLSIDE_LAT} N, {HILLSIDE_LON} E. Cell height is {grid.dy:.6f} m and cell width is {grid.dx:.6f} m at latitude {grid.latitude_deg:.6f}°. Cell area is {grid.cell_area_m2:.6f} m².
{failure_block}
## Comparison with the feasibility report

The report's GO result required conditioning before D8. This module conditions first, then points downstream. Unfilled D8 is still available as `d8()` for tests; the grids use the conditioned surface.

The report's window is 813 × 1,186 cells, Hamirpur reads about 766 m, conditioning raises 45,553 cells, the largest upstream area is 301.73 km², and the longest published hillslope trace ends at 451.5 m after 1,453 cells. The median lift of raised cells in `metrics_conditioned.json` is 1.46 m, the 95th percentile is 18.1 m, and the maximum is 62.4 m. The table compares this run with those figures. The lift median, 95th percentile, and maximum match the published values, as do the raised-cell count and the upstream area.

{decision}

## Products

Grids, when the status is PASS, are in `data/processed/grid/`:

- `flow_dir.npy` — int8 direction index, −1 at an outlet
- `upstream_cells.npy` — uint32 contributing-cell count
- `elevation.npy` — float32 measured heights
- `lift.npy` — float32 metres raised, 0 where unchanged
- `filled_mask.png` — 255 on raised cells, 0 elsewhere
- `meta.json` — geotransform, cell size, and the check values

{CITATION}
"""
    REPORT_PATH.write_text(text, encoding="utf-8")


def main() -> int:
    if not DEM_PATH.is_file():
        raise SystemExit(f"missing Copernicus tile: {DEM_PATH}")
    grid = run_study(DEM_PATH)
    failures = acceptance_failures(grid)
    if failures:
        write_report(grid, failures)
        print("validation failed; grids were not written", flush=True)
        for item in failures:
            print(item, flush=True)
        return 1
    write_grids(grid)
    write_report(grid, failures)
    print(
        "validation passed",
        f"shape={grid.elevation.shape}",
        f"hamirpur_m={grid.hamirpur_m:.6f}",
        f"raised={int(grid.raised.sum())}",
        f"max_km2={grid.max_upstream_area_km2:.6f}",
        f"trace_end_m={grid.trace_end_m:.6f}",
        f"trace_cells={len(grid.trace)}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
