"""Recompute the Kunah window from the original Copernicus tile.

This repeats priority flood and D8 and compares the result with the published
feasibility figures. It does not download a replacement tile. When the tile is
not in the checkout, the test is skipped and the reason is printed. The other
tests keep checking the committed processed grids.
"""

import pytest

from hydrology.study import DEM_PATH, acceptance_failures, run_study

_TILE_MISSING = (
    "Optional full-tile validation skipped: "
    f"{DEM_PATH} is not available. "
    "Processed-grid tests still run. "
    "Place the Copernicus GeoTIFF at that path to run this check."
)

pytestmark = pytest.mark.skipif(not DEM_PATH.is_file(), reason=_TILE_MISSING)


def test_conditioned_kunah_window_matches_the_feasibility_run():
    grid = run_study(DEM_PATH)
    failures = acceptance_failures(grid)
    assert failures == []
