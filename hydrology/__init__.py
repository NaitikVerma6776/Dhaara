"""Reusable hydrology for the Kunah Khad window.

The numeric kernels match the feasibility scripts: tie-point window read,
priority flood with a 1 mm epsilon, D8 direction indexes, accumulation, and
downstream tracing. Facility traces follow those stored pointers. They do not
recompute priority flood or D8. Plotting stays in ``feasibility/``.
"""

from hydrology.condition import lift_metres, modified_mask, priority_flood
from hydrology.d8 import accumulate, d8, downstream_pointers, step, trace_from
from hydrology.grid import cell_centers, cell_metres, load_dem_window, lonlat_to_rc, meters_per_degree
from hydrology.study import acceptance_failures, process_window, run_study

__all__ = [
    "accumulate",
    "acceptance_failures",
    "cell_centers",
    "cell_metres",
    "d8",
    "downstream_pointers",
    "lift_metres",
    "load_dem_window",
    "lonlat_to_rc",
    "meters_per_degree",
    "modified_mask",
    "priority_flood",
    "process_window",
    "run_study",
    "step",
    "trace_from",
]
