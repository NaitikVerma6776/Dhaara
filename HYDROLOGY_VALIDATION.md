# Hydrology validation

**Status:** PASS

This run repeats the Kunah Khad priority-flood and D8 processing on `feasibility/data/copernicus_glo30_N31_E076.tif`. The window, the 1 mm epsilon, the neighbour order, and the metre scale are the ones used in `DOWNSTREAM_FEASIBILITY_REPORT.md` and `feasibility/data/metrics_conditioned.json`.

## Checks

| Quantity | Feasibility result | This run | Match |
| --- | --- | --- | --- |
| Window | 813 × 1186 | 813 × 1186 | yes |
| Hamirpur elevation | 765.854187 m (within 0.1 m) | 765.854187 m | yes |
| Raised cells | 45553 | 45553 | yes |
| Largest upstream area | 301.730329 km² (within 0.1 km²) | 301.730329 km² | yes |
| Hillside trace end | 451.5 m | 451.500000 m | yes |
| Hillside trace length | 1453 cells | 1453 cells | yes |
| Hillside start elevation | 965.855286 m | 965.855286 m | yes |
| Median lift of raised cells | 1.462857 m | 1.462857 m | yes |
| 95th percentile lift | 18.091517 m | 18.091517 m | yes |
| Maximum lift | 62.428678 m | 62.428678 m | yes |

Hamirpur is the OpenStreetMap node at 31.6848695 N, 76.5254488 E. The hillside start is the cell centre 31.698194444444443 N, 76.6048611111111 E. Cell height is 30.800306 m and cell width is 26.340554 m at latitude 31.674028°. Cell area is 811.297134 m².

## Comparison with the feasibility report

The report's GO result required conditioning before D8. This module conditions first, then points downstream. Unfilled D8 is still available as `d8()` for tests; the grids use the conditioned surface.

The report's window is 813 × 1,186 cells, Hamirpur reads about 766 m, conditioning raises 45,553 cells, the largest upstream area is 301.73 km², and the longest published hillslope trace ends at 451.5 m after 1,453 cells. The median lift of raised cells in `metrics_conditioned.json` is 1.46 m, the 95th percentile is 18.1 m, and the maximum is 62.4 m. The table compares this run with those figures. The lift median, 95th percentile, and maximum match the published values, as do the raised-cell count and the upstream area.

Every acceptance check matches the conditioned feasibility run. The processed grids were written. The hydrology engine is ready for a later trace function and facility intersection. This run did not start an API or a map.

## Products

Grids, when the status is PASS, are in `data/processed/grid/`:

- `flow_dir.npy` — int8 direction index, −1 at an outlet
- `upstream_cells.npy` — uint32 contributing-cell count
- `elevation.npy` — float32 measured heights
- `lift.npy` — float32 metres raised, 0 where unchanged
- `filled_mask.png` — 255 on raised cells, 0 elsewhere
- `meta.json` — geotransform, cell size, and the check values

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
