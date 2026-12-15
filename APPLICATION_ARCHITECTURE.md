# Downstream application architecture

**Status:** implemented as a local application. The FastAPI process in `server/` and the React map in `web/` are the running product. Nothing in this repository is deployed, and it does not create cloud resources. Operator instructions are in `README.md`. The HTTP contract is in `API.md`.  
**Feasibility decision this implementation follows:** GO, only with priority-flood conditioning before D8. See `DOWNSTREAM_FEASIBILITY_REPORT.md`.  
**Study area:** the Kunah Khad window already clipped and tested. No second catchment.

The application lets a person click a hillside and see the downstream drainage path from the conditioned Copernicus surface, the cells that were raised so that path could exist, the OpenStreetMap schools, colleges, hospitals, and clinics whose own downstream trace meets that path, and one waterway pinpoint when the path meets the rule in section 8.

It does not predict floods, estimate depth or arrival time, or say that a facility is safe or unsafe.

---

## 1. What already exists

| Path | Role in the application |
| --- | --- |
| `feasibility/data/copernicus_glo30_N31_E076.tif` | Source elevation. 3,600 × 3,600, 1 arc-second, EPSG:4326, EGM2008 heights. Read, do not replace. |
| `feasibility/data/osm_kunah.json` | The OpenStreetMap extract used in the study: 15 river ways, 6 stream ways, 27 hospitals, 9 clinics, 3 schools, 3 colleges. |
| `feasibility/analyze_drainage.py` | Validated grid window, metre scale, D8, accumulation, and tracing. Direction is an index into the eight neighbours. Index −1 means “no downhill neighbour.” A northward step must not be stored as −1. |
| `feasibility/analyze_conditioned.py` | Validated priority flood. Cells that cannot drain are lifted to 1 mm above the spill already reached. D8 then runs on that surface. |
| `feasibility/data/metrics_conditioned.json` | Acceptance numbers for the precompute: largest upstream area 302 km², 45,553 cells raised, hillslope traces whose downstream halves sit 15–78 m from mapped waterways. |

The running API reads `data/processed/grid/` and `feasibility/data/osm_kunah.json`. It does not open the GeoTIFF on a request, and it does not recompute priority flood or D8. The original tile remains a local input for `python -m hydrology.precompute` and is excluded from the public submission. `conditioned_longest_trace.json` remains a regression fixture. It is not the line drawn for every click.

---

## 2. Stack

| Layer | Choice | Why |
| --- | --- | --- |
| Frontend | React, TypeScript, Vite | Matches the participant’s stack. |
| Map | Leaflet with an OpenStreetMap raster base | No API key. The screen projection is Web Mercator. The hydrological math is not done in that projection. |
| API | Python, FastAPI | Small JSON API over a precomputed grid. |
| Rasters | NumPy arrays in `data/processed/grid/`. tifffile reads the GeoTIFF tie points only when the grids are rebuilt | The API loads the processed arrays. The reader used to build them is tifffile, not Rasterio. The acceptance checks still require the Hamirpur cell height and the 813 × 1,186 window. |
| Flow | The existing priority-flood and D8 functions, moved into an importable module without plotting code | The GO result belongs to this method. |

No database server is required for version 1. The grid is a few megabytes and stays in the API process. Facilities are a few dozen records.

---

## 3. Coordinate system and distances

Two uses of “metres” are kept separate.

**Hydrological grid.** The computation stays on the geographic cells of the clipped Copernicus tile. Resampling into a projected raster would change elevations and void the feasibility result.

- Window, including the 0.01° pad already used: south 31.5613888889, north 31.7866666667, west 76.3563888889, east 76.6852777778.
- Cell size: 1/3600 degree.
- Ground size at the window centre latitude 31.6740277778°: **30.8003 m** north–south, **26.3406 m** east–west, from the same `meters_per_degree` formula as the study.
- D8 slope uses those two lengths. A diagonal step is the hypotenuse, about 40.5 m.
- Path length reported to the user is the sum of those step lengths. It is the length of the cell chain, not the straight distance from the click to the outlet.

**Map display.** GeoJSON coordinates are longitude and latitude (EPSG:4326). Leaflet draws them on Web Mercator tiles. Web Mercator is only the picture.

EPSG:32643 (UTM zone 43N) covers this longitude and is the right projected system if a later measurement needs a standard metre CRS. Version 1 does not reproject the DEM into it.

---

## 4. How a click becomes a drainage path

### 4.1 Snap

The click is assigned to the one DEM cell whose centre is nearest under the study geotransform (`lonlat_to_rc` in the feasibility code). That assignment moves the point by at most half a cell, about 15 m.

That cell is already a node of the D8 network. Every finite cell has a conditioned receiver. The path is the chain of those receivers.

The click is not moved onto a high-accumulation channel. Moving it there would discard the hillslope the user selected and replace the hydrological path with a jump across the hillside.

### 4.2 Downstream path

From the snapped cell, follow the receiver index until the receiver is −1, the next cell would leave the grid, or a cell repeats. The feasibility tracer caps this at 20,000 steps. The longest validated path was 1,453 cells.

Each vertex in the response is a cell centre, plus:

- original elevation in metres
- conditioned elevation in metres
- lift in metres (conditioned minus original); zero when the cell was not raised
- upstream area in km², from cell count times 811.297 m²
- whether this cell was one of the 45,553 raised cells

Upstream area is context for how large a channel the path has joined. It is not a flood depth.

### 4.3 Cells modified by depression filling

Two displays:

1. Along the selected path, vertices with lift greater than 0 are drawn as a distinct mark. A step that climbs on the original surface is a filled pit, and the panel states the largest lift on that path.
2. A map layer of all raised cells in the window, so the conditioning is visible before a click. This layer is a static raster mask aligned to the study bounds, generated once. Serving 45,553 cell polygons on every page load is unnecessary.

The copy on that layer says these cells were raised so steepest descent could cross a pit or a flat. The 1 mm added above a spill is part of the method. The median lift in the study was 1.46 m and the maximum was 62.4 m.

---

## 5. How a facility is connected

Connection is hydrological, on the same receiver graph.

Precompute, once per facility, the downstream cell chain from the cell that contains the facility’s OpenStreetMap coordinate. Store that chain as row/column pairs.

At request time, the selected path is a set of cells. A facility is **on this drainage path** when the two chains share at least one cell. The shared cell farthest upstream on the selected path is the meeting cell. The response includes:

- the meeting cell’s centre
- the distance along the selected path from the click to that meeting cell, in the D8 step metres
- the facility’s OpenStreetMap id, name, and amenity tag
- `source: "openstreetmap"`
- `verified: false`

A facility whose chain never meets the selected path is omitted from the connected list. It can still appear on the base map as a mapped place that drains elsewhere.

This rule covers three real situations:

- The facility cell lies on the selected path, so the meeting cell is the facility cell.
- The facility sits on a tributary that joins the selected path downstream. The chains meet at the confluence.
- The facility drains across a ridge into another valley. The chains do not meet. The ridge test in the study (two starts 708 m apart, outlets 37 km apart) is the situation this rule must keep separate.

A short straight-line distance is not a connection. A place can sit near the path on the map and drain the other way. Tests in section 12 lock that in.

### Mapped and verified

Every facility in version 1 is **mapped**, not **verified**.

| Word in the interface | Meaning |
| --- | --- |
| Mapped | An OpenStreetMap node or way with amenity `school`, `college`, `university`, `hospital`, `clinic`, or `doctors`, inside the extract. The point is the node, or the mean of a way’s nodes. |
| Verified | Someone has confirmed the place, the coordinate, and the drainage cell on the ground. The study did not do that. The API field stays `verified: false`. The interface does not offer a “safe” or “unsafe” state. |

The extract loaded by the API has 3 schools, 3 colleges, 27 hospitals, and 9 clinics. The feasibility report records a 2013 count of 794 first-order streams in this basin. This OpenStreetMap extract contains 21 waterway ways, and only the Beas is named. The panel says the facility dataset is incomplete and is not independently verified. A place is absent from the connected list when its stored chain does not meet the selected path, or when that place could not be traced. That absence does not mean the hillside has no school.

Hospital tags in this extract include small clinics. The amenity tag is shown as mapped. The application does not reclassify it.

---

## 6. Storage and serving

Precompute runs offline, once, from the existing DEM and OSM files. The API loads the products at startup and does not recompute the flood or D8 on a click.

| Artifact | Contents | Approximate size |
| --- | --- | --- |
| `data/processed/grid/flow_dir.npy` | int8 receiver index, −1 for an outlet | about 1 MB |
| `data/processed/grid/upstream_cells.npy` | uint32 contributing-cell count | about 4 MB |
| `data/processed/grid/elevation.npy` | float32 original heights | about 4 MB |
| `data/processed/grid/lift.npy` | float32 metres raised; 0 where unchanged | about 4 MB |
| `data/processed/grid/meta.json` | geotransform, dy, dx, cell area, window, acceptance stats | negligible |
| `data/processed/grid/filled_mask.png` | single-band mask for the map overlay | small |
| `feasibility/data/osm_kunah.json` | the 42 facilities and 21 waterways; chains and the waterway index are built in memory at startup | under 1 MB |

The full DEM tile stays at `feasibility/data/copernicus_glo30_N31_E076.tif`. The precompute reads it. The browser never downloads it, and `.gitignore` keeps the tile out of the public submission.

A click walks one chain of at most a few thousand cells and tests the stored facility chains against that set. That is a memory lookup, not a raster scan and not a call to a public elevation service.

`GET /api/study`, `GET /api/facilities`, and `GET /api/filled-mask` are served by the API. The Vite dev server proxies them. It does not keep a copy in `web/public`. The trace endpoint stays on the API because it depends on the click.

---

## 7. Frontend and backend communication

The browser and the API are separate processes in development.

- Vite dev server on port 5173.
- FastAPI on port 8000.
- The browser calls `/api/...`. Vite proxies that prefix to port 8000 so the page and the API share an origin in development.

Production for a later day is a static frontend and one API process. This document does not deploy either.

```text
Click on Leaflet
    → POST /api/trace { latitude, longitude }
    → API snaps to a cell, walks stored receivers, intersects facility chains, looks for one waterway join
    → GeoJSON path + connected mapped facilities + waterway_join or null
    → React draws the path, the facility markers, and, when present, the matched way and its pinpoint
```

Base data loads once:

```text
GET /api/study
GET /api/facilities
GET /api/filled-mask    only after the raised-cell control is turned on
```

There is no `GET /api/waterways`. The matched way is part of the trace response.

---

## 8. API

JSON only. No accounts. Coordinates in the request are WGS84 degrees. Distances in the response are metres along D8 steps unless a field name says otherwise.

### `GET /api/study`

Study bounds, cell size, DEM citation, OSM attribution, facility counts, and the sentences the interface must show.

```json
{
  "name": "Kunah Khad",
  "bounds": { "south": 31.5613888889, "north": 31.7866666667, "west": 76.3563888889, "east": 76.6852777778 },
  "cell_height_m": 30.8003,
  "cell_width_m": 26.3406,
  "max_upstream_area_km2": 301.73,
  "cells_raised": 45553,
  "facility_counts": { "school": 3, "college": 3, "hospital": 27, "clinic": 9 },
  "statements": [
    "Drainage geometry from a 30 m surface model. Not a flood forecast.",
    "Facilities are places mapped in OpenStreetMap. They are not a verified inventory and this map does not say whether they are safe.",
    "Mapped waterways are incomplete. Small computed branches were not confirmed against a full stream survey."
  ]
}
```

The numeric fields are filled from `meta.json` after the precompute, not typed in by hand. The precompute must reproduce the study’s largest area within 0.1 km² and the raised-cell count exactly. If it does not, the precompute fails and the API does not start. The served study document is `study_document` in `server/service.py`. It also includes `shape`, `cell_area_m2`, `citation`, and `dem`.

### Waterway pinpoint

The API does not publish every OpenStreetMap waterway. `POST /api/trace` adds `waterway_join`, an object or `null`.

The object is the first run of three consecutive path cells that are all within 60 m of the same mapped river or stream, starting only once that cell drains at least 50 km². The point is that cell’s centre. Fields include `osm_type`, `osm_id`, `name` (null when the way is unnamed), `waterway`, latitude, longitude, `distance_along_path_m`, `gap_m`, `upstream_area_km2`, `verified` (false), `note`, and `geometry` (the stored way). The path geometry is not edited. On the known hillside this is unnamed stream way 284637232, about 10.7 km along the path. `null` means no run qualified. The note and the panel sentence for that case are in `API.md`.

### `GET /api/facilities`

GeoJSON of all mapped facilities, for the base map. Properties include `verified: false`, `amenity`, `name`, `osm_id`. This list is every mapped place, not the connected subset.

### `GET /api/filled-mask`

A PNG written by the precompute, served as `image/png`. Pixel value 255 means the cell was raised, and 0 means it was not. The map places it with the bounds from `GET /api/study`. There is no world file. The legend text is in the page, and the study statements come from `/api/study`.

### `POST /api/trace`

Request:

```json
{ "latitude": 31.6981944444, "longitude": 76.6048611111 }
```

Success, 200. The JSON below shows the shape of the response. The names and round numbers are illustrations. The live hillside result, including `waterway_join`, is the one described in `API.md` and `README.md`.

```json
{
  "snapped_cell": {
    "row": 0,
    "col": 0,
    "latitude": 31.6981944444,
    "longitude": 76.6048611111,
    "snap_distance_m": 8.2
  },
  "upstream_area_km2": 0.01,
  "path": {
    "type": "LineString",
    "coordinates": [[76.6048611111, 31.6981944444]]
  },
  "vertices": [
    {
      "latitude": 31.6981944444,
      "longitude": 76.6048611111,
      "elevation_m": 965.86,
      "lift_m": 0.0,
      "filled": false,
      "upstream_area_km2": 0.01,
      "distance_from_start_m": 0.0
    }
  ],
  "path_length_m": 40120.0,
  "max_lift_on_path_m": 15.0,
  "end_reason": "outlet",
  "connected_facilities": [
    {
      "osm_id": 0,
      "name": "Example School",
      "amenity": "school",
      "latitude": 31.7,
      "longitude": 76.6,
      "source": "openstreetmap",
      "verified": false,
      "meeting_latitude": 31.69,
      "meeting_longitude": 76.55,
      "distance_along_path_m": 1200.0
    }
  ],
  "channel_note": "Cells on this path that drain at least 50 km² matched mapped waterways closely in the feasibility study. Smaller branches did not have a complete stream map to check against."
}
```

`end_reason` is `outlet` when the receiver is −1, or `left_window` when the next cell would leave the grid. Both are honest stops. The path is still the cells visited.

`channel_note` does not change with a homemade danger colour. The map may draw the part of the path whose upstream area is at least 50 km² in a stronger stroke, and the remainder in a lighter stroke, with those words in the legend: “large channel, compared with OpenStreetMap in the study” and “smaller branch, stream map incomplete.”

### Errors

| Situation | HTTP | Body |
| --- | --- | --- |
| Latitude or longitude missing, or not a number | 400 | `{ "error": "invalid_coordinates" }` |
| Point outside the study window | 422 | `{ "error": "outside_study_area", "bounds": { } }` |
| Cell has no elevation (not expected in this window) | 422 | `{ "error": "missing_elevation" }` |
| Precompute acceptance check failed at startup | 503 | `{ "error": "grid_not_loaded" }` |

The interface shows a sentence for each code. An outside click does not draw a line to the nearest cell inside the window.

---

## 9. Map layers

Bottom to top:

1. OpenStreetMap raster tiles, with “© OpenStreetMap contributors” visible.
2. Filled-cell mask, off by default, toggled from the legend. The legend states how many cells were raised and that those cells are model adjustments, not observed water.
3. All mapped facilities, small markers by amenity, on by default. A solid marker means that place’s drainage meets the selected path. An outline means it does not. Before a path exists, the legend says connection has not yet been determined. The legend also says the places are mapped in OpenStreetMap and are not independently verified.
4. After a successful trace: the selected path, drawn darker where upstream area is at least 50 km² and lighter before that. Selecting a facility draws its stored drainage chain as a dashed line and marks the meeting cell. When `waterway_join` is present, the map draws that one mapped way and a blue downward triangle on the path cell. Modified cells are not drawn on the map. They are amber marks on the elevation profile.

The map opens on the study bounds. A click outside those bounds shows the outside-study message and leaves the previous path in place until a valid click replaces it.

No layer uses the words warning, alert, evacuate, danger, flood risk, or safe.

Copernicus attribution stays in the footer, including the modified-data notice required by the WorldDEM-30 licence, and the sentence that Copernicus organisations are not liable and do not endorse the project.

---

## 10. Incomplete data and invalid selections

The study panel is always visible, not behind a disclosure click:

- 30 m surface model, including trees and roofs.
- Conditioning raised 4.7% of cells, up to 62.4 m.
- 92% of cells draining at least 50 km² were within 150 m of a mapped waterway. Smaller branches were not confirmed that way.
- Facility counts from this extract.
- “Not a flood forecast. Not a statement about safety.”

An empty connected list is a normal result. The copy is: “No mapped school, college, hospital, or clinic has a downstream trace that meets this path. The OpenStreetMap extract has 3 schools and 3 colleges in the whole window.”

Invalid selections:

- Outside the window: message, no new line.
- Click on a cell that is an outlet: a one-cell path and the sentence “This cell has no downhill neighbour inside the study window.”
- Network or 503: “The drainage grid is not available.” No invented path.

---

## 11. Folder structure

```text
genh/
  README.md
  API.md
  APPLICATION_ARCHITECTURE.md
  DOWNSTREAM_FEASIBILITY_REPORT.md
  requirements.txt
  feasibility/                         study inputs and the original analysis scripts
    data/
      copernicus_glo30_N31_E076.tif    local only; ignored by git
      osm_kunah.json
      metrics_conditioned.json         regression target
    analyze_drainage.py
    analyze_conditioned.py
  hydrology/                           pure functions, no HTTP, no plots
    grid.py                            window, geotransform, metres
    d8.py                              direction index, accumulate, trace
    condition.py                       priority flood, epsilon 0.001 m
    path.py                            snap walk, path length, profile fields
    facilities.py                      parse OSM, downstream chains, intersection
    waterways.py                       60 m, three-cell, 50 km² pinpoint
    precompute.py                      writes data/processed and checks acceptance
    study.py                           window processing and acceptance values
  data/
    processed/grid/                    arrays the API serves
  server/
    main.py                            FastAPI app
    grid_store.py                      loads the arrays once
    service.py                         study document and trace response
  web/
    index.html
    package.json
    vite.config.ts                     dev proxy /api and /health to port 8000
    src/
      main.tsx
      App.tsx
      api.ts
      map/
        StudyMap.tsx
        layers.ts
      panel/
        TracePanel.tsx
        FacilityPanel.tsx
        Legend.tsx
        ElevationProfile.tsx
        Limitations.tsx
      types.ts
  tests/
    test_grid_matches_study.py
    test_d8_direction_index.py
    test_synthetic_terrain.py
    test_path.py
    test_facilities.py
    test_waterways.py
    test_api_errors.py
```

`hydrology` is imported by the precompute script and by the tests. The feasibility scripts can later call it, but version 1 does not need to rewrite those scripts. The acceptance test compares outputs with `metrics_conditioned.json`.

---

## 12. Processing pipeline

```text
copernicus_glo30_N31_E076.tif
        │
        ▼
  clip to the Kunah window (813 × 1186)
        │
        ├─ elevation.npy
        │
        ▼
  priority flood, epsilon = 0.001 m
        │
        ├─ lift.npy
        ├─ filled_mask.png
        │
        ▼
  D8 on the conditioned surface
  distances 30.8003 m and 26.3406 m
        │
        ├─ flow_dir.npy
        ▼
  accumulation
        │
        ├─ upstream_cells.npy
        ▼
  acceptance check against the study
  (max area, raised-cell count, Hamirpur height)

osm_kunah.json
        │
        ▼
  API startup, in memory
        ├─ trace each facility on flow_dir.npy
        └─ index river and stream ways for the pinpoint
```

The API does not write `waterways.geojson`, `facilities.geojson`, or `facilities_traces.npz`.

The API process:

```text
load meta, flow_dir, elevation, lift, upstream
load facility chains and the waterway index from osm_kunah.json
        │
POST /api/trace
        │
        ├─ reject bad or out-of-window coordinates
        ├─ snap to cell
        ├─ walk receivers
        ├─ intersect facility chains
        └─ search the path for one waterway join
```

Acceptance check, all required before the API serves traffic:

| Check | Study value |
| --- | --- |
| Window shape | 813 × 1,186 |
| Elevation at the OSM Hamirpur node (31.6848695 N, 76.5254488 E) | 765.9 m, within 0.1 m |
| Cells with lift > 0 | 45,553 |
| Maximum upstream area | 301.73 km², within 0.1 km² |
| A trace from 31.6981944444 N, 76.6048611111 E | ends at 451.5 m and has more than 1,000 cells |

Those figures are from `metrics_conditioned.json` and the feasibility report. A precompute that misses them does not get a fallback path.

---

## 13. Frontend components

| Component | Responsibility |
| --- | --- |
| `StudyMap` | Leaflet map, study bounds, click handler, path, facility markers, selected facility chain, and the single waterway match. |
| `layers.ts` | Facility symbols and the split between the lighter and darker parts of the path. |
| `TracePanel` | Path length, elevations, modified-cell count, outlet explanation, waterway detail, and the elevation profile. |
| `FacilityPanel` | Mapped places, connected and not connected, and the selected place’s meeting cell. |
| `Legend` | Window, path, markers, connection status, and the raised-cell control. |
| `ElevationProfile` | Elevation in metres along the path. Amber marks on this chart are modified cells. |
| `Limitations` | The statements from `GET /api/study`. |
| `api.ts` | Fetch wrappers and the error codes. |
| `types.ts` | The trace response types, including `verified: false` as a literal. |

Marker colour distinguishes amenity (school or college, hospital, clinic). A second style distinguishes “on this path” from “mapped, drains elsewhere.” Neither style means danger or safety.

The page title and the first heading describe drainage geometry in the Kunah Khad window. They do not say flood, risk, or warning.

---

## 14. Testing strategy

Tests run in pytest against `hydrology` and the FastAPI app, with the real processed grid when it exists, and with tiny synthetic arrays when the test is about the rule.

**Grid lock.** `test_grid_matches_study.py` runs the acceptance table in section 12. This is the test that the application is still the method that received GO.

**Direction index.** A cell whose steepest neighbour is due north stores a non-negative index, and `step` moves one row toward smaller row numbers. This guards the bug that treated north as “no neighbour.”

**Synthetic terrain, no real geography claimed.**

- A plane sloping southeast sends every pointer toward the low corner, and accumulation increases toward that corner.
- A ridge produces two outlets. A start west of the ridge never enters the east basin.
- A one-cell pit stops unfilled D8 and drains after priority flood.
- A block of equal heights drains after priority flood.
- A patch of NaN stops the trace at the hole.

**Facilities.**

- A facility cell that lies on the traced path is returned, with `verified` false.
- A facility whose chain joins the path downstream is returned, and `distance_along_path_m` is the D8 length to the meeting cell.
- A facility whose chain ends in another outlet is not returned, even if the Euclidean distance from the point to the path is one cell.

**API.**

- Non-numeric body → 400.
- A coordinate just outside the window → 422 and an empty path.
- The known hillside coordinate → 200, path end elevation 451.5 m.

The browser suite in `web/` uses Vitest. It loads the real API, clicks the known hillside, checks the 29 and 13 facility split, opens GSS School and its stored chain, checks the waterway detail for way 284637232, and checks that an outside click keeps the previous path. `web/src/panel/TracePanel.test.tsx` checks the sentence used when `waterway_join` is null.

---

## 15. Implementation sequence

These steps are present in the local tree. Later work did not weaken the acceptance checks.

1. **Hydrology module and precompute.** Priority flood, D8, accumulation, and tracing live in `hydrology/`. `data/processed/grid/` passed the acceptance table.
2. **Trace function.** Snap, walk, path length, and lift along the path. Unit tests use the known start cell.
3. **Facility chains and intersection.** The 42 chains are built when the API loads. Tests cover an on-path place, a tributary join, and a nearby place that drains to another outlet.
4. **FastAPI.** `GET /health`, `GET /api/study`, `GET /api/facilities`, `GET /api/filled-mask`, and `POST /api/trace`. The process refuses to serve if the acceptance check fails. There is no `GET /api/waterways`. The pinpoint is `waterway_join` on the trace.
5. **Leaflet map.** Study bounds, facilities, filled mask, click, path, waterway pinpoint, and the limitations panel.
6. **Copy pass.** The interface keeps the flood, safety, and attribution sentences in section 10.

The acceptance table in section 12 is still the check that the method matches the study.

---

## 16. Out of scope for version 1

- Any catchment besides this Kunah window.
- User accounts, photos, comments, and edits to OpenStreetMap.
- A second DEM, a bare-earth model, or a resample onto UTM.
- Alerts, SMS, and any sentence that tells someone to leave or to stay.
- Treating the 302 km² figure as an official catchment area.
- Deploying the API or the frontend.

---

## 17. Where the implementation stands

The acceptance checks in section 12 have passed. `data/processed/grid/meta.json` records `acceptance_passed: true`. The API loads those arrays. The map is the React application in `web/`.

The original Copernicus GeoTIFF stays on the machine that built the grids. `.gitignore` excludes `feasibility/data/*.tif`, so that tile is not part of the public submission yet. Rebuilding the grids with `python -m hydrology.precompute` needs that tile and Pillow. Serving the API does not.
