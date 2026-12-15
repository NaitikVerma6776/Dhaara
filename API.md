# Downstream API

Local JSON API over the precomputed Kunah Khad grids. It does not recompute priority flood or D8, and it does not start a frontend or a cloud service.

```text
uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Interactive schemas are served at `/docs` and `/openapi.json` while that process is running.

The grids loaded at startup are `data/processed/grid/`. If they are missing, or if they fail the feasibility checks (813 × 1,186, Hamirpur near 765.9 m, 45,553 raised cells, largest upstream area near 301.73 km², known hillside trace ending at 451.5 m), every data endpoint returns **503**.

A selected point is assigned to the DEM cell whose centre is nearest. The path then follows the stored direction index from cell to cell. Path length is the sum of those steps, using 30.800306 m north–south and 26.340554 m east–west. It is not the straight distance from the start to the end.

A point whose nearest cell is outside the loaded grid is rejected. The API does not move that point onto the nearest cell inside the grid. Cell centres on the outer row or column can sit a few metres outside the clip rectangle, because the rectangle cuts through those pixels. Those centres are still valid selections.

## `GET /health`

**200**

```json
{
  "status": "ok",
  "acceptance_passed": true,
  "grid_shape": [813, 1186],
  "cells_raised": 45553
}
```

**503** when the grid is not loaded:

```json
{
  "status": "unavailable",
  "error": "grid_not_loaded",
  "acceptance_passed": false
}
```

## `GET /api/study`

Bounds, cell size, and the limitation sentences. Numbers come from the loaded grid.

**200**

```json
{
  "name": "Kunah Khad",
  "bounds": {
    "south": 31.56138888888889,
    "north": 31.78666666666667,
    "west": 76.35638888888887,
    "east": 76.68527777777778
  },
  "shape": [813, 1186],
  "cell_height_m": 30.800306087850423,
  "cell_width_m": 26.340554277449503,
  "cell_area_m2": 811.2971342690824,
  "max_upstream_area_km2": 301.7303285031487,
  "cells_raised": 45553,
  "facility_counts": { "school": 3, "college": 3, "hospital": 27, "clinic": 9 },
  "statements": [
    "Drainage geometry from a 30 m surface model. Not a flood forecast.",
    "Facilities are places mapped in OpenStreetMap. They are not a verified inventory and this map does not say whether they are safe.",
    "Mapped waterways are incomplete. Small computed branches were not confirmed against a full stream survey."
  ],
  "citation": "Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.",
  "dem": "feasibility/data/copernicus_glo30_N31_E076.tif"
}
```

**503:** `{ "error": "grid_not_loaded" }`

## `GET /api/filled-mask`

The precomputed PNG. Pixel value 255 is a cell raised during conditioning. Pixel value 0 was not raised. Place it with the bounds from `GET /api/study`.

**200:** `image/png`

**503:** `{ "error": "grid_not_loaded" }`

## `GET /api/facilities`

Every school, college, hospital, and clinic in `feasibility/data/osm_kunah.json`. This is the whole extract, not the places connected to one hillside. A node keeps its coordinate. A way is represented by the mean of its geometry, without a repeated closing vertex. The same OpenStreetMap type and id is returned once. Names and amenity tags are copied as mapped, including a missing name as `null`.

`verified` is false on the collection and on every feature. `trace_status` is `traced` when the facility cell has elevation and a downstream chain was walked on the stored D8 pointers, `missing_elevation` when that cell has no elevation, and `outside_study_area` when the point snaps outside the loaded grid. An outside point is still listed. It is not moved onto a cell inside the window, and it is not given a drainage chain.

**200**

```json
{
  "type": "FeatureCollection",
  "source": "openstreetmap",
  "attribution": "© OpenStreetMap contributors, ODbL",
  "verified": false,
  "notice": "This dataset is incomplete. Facilities are mapped in OpenStreetMap and are not independently verified.",
  "counts": { "school": 3, "college": 3, "hospital": 27, "clinic": 9 },
  "features": []
}
```

The live body has 42 features. Each feature geometry is a GeoJSON point, `[longitude, latitude]`. Properties include `osm_type`, `osm_id`, `name`, `amenity`, `category` (the same amenity tag), `source` (`openstreetmap`), `osm_source` (the OpenStreetMap `source` tag, or null), `verified`, `in_window`, `trace_status`, and `drainage_path`. `drainage_path` is the cell centres of the chain already walked from the stored D8 pointers, in downstream order, as `[longitude, latitude]`. It is empty when no chain was walked. It is not a new route and it is not a straight line from the facility to the selected hillside.

**503** when the grid is not loaded: `{ "error": "grid_not_loaded" }`

**503** when the extract could not be read: `{ "error": "facilities_not_loaded", "notice": "..." }`

## `POST /api/trace`

Request:

```json
{ "latitude": 31.698194444444443, "longitude": 76.6048611111111 }
```

This is the cell centre of the longest conditioned hillside trace in the feasibility study.

**200.** The live body contains all 1,453 vertices and the same number of GeoJSON positions. The example below keeps the summary and the first, second, and last vertices. The first step is one cell south, 30.800306 m, which is the steepest neighbour at that cell.

`vertices` is the elevation profile, in downstream order. `distance_from_start_m` is the D8 length from the snapped cell. `modified: true` means priority flood raised that cell. `conditioned_elevation_m` is the measured elevation plus that lift.

```json
{
  "snapped_cell": {
    "row": 319,
    "col": 895,
    "latitude": 31.698194444444443,
    "longitude": 76.6048611111111,
    "snap_distance_m": 0.0
  },
  "start_elevation_m": 965.8552856445312,
  "end_elevation_m": 451.5,
  "path_length_m": 48687.20475818013,
  "max_lift_on_path_m": 24.933420181274414,
  "modified_cell_count": 768,
  "cell_count": 1453,
  "reached_outlet": true,
  "end_reason": "outlet",
  "upstream_area_km2": 0.0008112971342690825,
  "path": {
    "type": "LineString",
    "coordinates": [
      [76.6048611111111, 31.698194444444443],
      [76.6048611111111, 31.697916666666668],
      [76.35986111111112, 31.786805555555556]
    ]
  },
  "vertices": [
    {
      "row": 319,
      "col": 895,
      "latitude": 31.698194444444443,
      "longitude": 76.6048611111111,
      "elevation_m": 965.8552856445312,
      "conditioned_elevation_m": 965.8552856445312,
      "lift_m": 0.0,
      "modified": false,
      "upstream_area_km2": 0.0008112971342690825,
      "distance_from_start_m": 0.0
    },
    {
      "row": 320,
      "col": 895,
      "latitude": 31.697916666666668,
      "longitude": 76.6048611111111,
      "elevation_m": 954.8712158203125,
      "conditioned_elevation_m": 954.8712158203125,
      "lift_m": 0.0,
      "modified": false,
      "upstream_area_km2": 0.001622594268538165,
      "distance_from_start_m": 30.800306087850423
    },
    {
      "row": 0,
      "col": 13,
      "latitude": 31.786805555555556,
      "longitude": 76.35986111111112,
      "elevation_m": 451.5,
      "conditioned_elevation_m": 451.5,
      "lift_m": 0.0,
      "modified": false,
      "upstream_area_km2": 301.7303285031487,
      "distance_from_start_m": 48687.20475818013
    }
  ],
  "channel_note": "Cells on this path that drain at least 50 km² matched mapped waterways closely in the feasibility study. Smaller branches did not have a complete stream map to check against.",
  "note": null,
  "connected_facilities": []
}
```

On this path the largest rise from one measured elevation to the next is 14.9996 m, in 99 steps that rise more than 2 m. That matches the feasibility report. `max_lift_on_path_m` is a different quantity: the largest amount conditioning added to any one cell on the path, here 24.933 m. The outlet cell drains 301.730 km², the largest value in the window.

`end_reason` is one of:

| Value | Meaning |
| --- | --- |
| `outlet` | The last cell has no downhill neighbour. `reached_outlet` is true. |
| `left_window` | The next cell would leave the grid. The path is not extended. |
| `cycle` | The next cell was already visited. The path is not extended. |
| `step_limit` | The walk reached 20,000 cells before an outlet. |
| `missing_elevation` | A cell downstream has no elevation. The path stops before that cell. |

For `left_window`, `cycle`, `step_limit`, and `missing_elevation`, the response is still **200**, `reached_outlet` is false, and `note` says the line was not extended. A one-cell outlet uses this note instead: "This cell has no downhill neighbour inside the study window."

GeoJSON positions are `[longitude, latitude]`.

`connected_facilities` lists mapped places whose stored downstream cells share a cell with this path. The meeting cell is the shared cell farthest upstream on the selected path. `distance_along_path_m` is that cell's distance from the selected start, measured along the path. A place that is merely near the line is omitted. Each item includes `osm_type`, `osm_id`, `name`, `amenity`, `category`, the OpenStreetMap `latitude` and `longitude`, `source` (`openstreetmap`), `osm_source`, `verified` (false), the meeting cell's row, column, latitude, and longitude, and `distance_along_path_m`. The array is empty when the extract is not loaded. The empty array in the abbreviated example above is only a placeholder. The live hillside response contains every mapped place whose downstream chain meets that path.

`waterway_join` is the first place this same path stays within 60 m of one mapped river or stream for three consecutive cells, and only once that cell drains at least 50 km². It is null when no such run exists. The point is that path cell's centre. The path is not moved onto the mapped line and is not extended. Fields are `osm_type`, `osm_id`, `name` (null when the way has no name), `waterway` (`river` or `stream`), `latitude`, `longitude`, `distance_along_path_m`, `gap_m`, `upstream_area_km2`, `source` (`openstreetmap`), `verified` (false), `note`, and `geometry` (the stored way, `[longitude, latitude]`). On the known hillside this is unnamed stream way 284637232, about 10.7 km along the path. The Beas is farther downstream and is not this marker. The example above omits the field; the live body includes it.

## What this API does not do

- It does not connect a facility by straight-line distance.
- It does not predict floods, depth, arrival time, or safety.
- It does not reload the Copernicus tile or rerun conditioning on a request.
- It does not draw every OpenStreetMap waterway. `waterway_join` is one sustained match on a channel draining at least 50 km², or null. A missing match is not proof that no stream exists.
- The 301.73 km² figure is the largest upstream area inside this rectangle, not an official catchment area.

### Errors

| Situation | HTTP | Body |
| --- | --- | --- |
| Latitude or longitude missing, not a number, or outside −90..90 / −180..180 | 400 | `{ "error": "invalid_coordinates" }` |
| Nearest DEM cell is outside the loaded grid | 422 | `{ "error": "outside_study_area", "bounds": { ... }, "path": { "type": "LineString", "coordinates": [] } }` |
| The selected cell has no elevation | 422 | `{ "error": "missing_elevation" }` |
| Grid failed to load | 503 | `{ "error": "grid_not_loaded" }` |

An outside point does not receive a drainage line. A cell that is already an outlet returns one vertex and a path length of 0.
