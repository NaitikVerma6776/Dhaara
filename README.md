# Downstream

Downstream shows the calculated drainage route from a clicked hillside in the Kunah Khad study window near Hamirpur. It also shows which mapped schools, colleges, hospitals, and clinics share that route, and the first place the route stays with one mapped river or stream.

The page is a local map. It uses a 30 m elevation model. It is not a flood forecast, hazard warning, or safety assessment.

## The problem

A point on a hillside and a building in the valley can look close on a map and still drain in different directions. Downstream answers a narrower question: from this elevation cell, which way does the conditioned terrain model drain, and which mapped facilities have their own downstream trace into that same path?

It does not estimate flood depth, arrival time, or whether a place is safe.

## Drainage calculations

The elevation is Copernicus WorldDEM-30 (GLO-30) for tile N31 E076. The study window is 813 by 1,186 cells, about 30.8 m north–south and 26.3 m east–west at latitude 31.67402777777778°.

Before the flow directions were stored, a priority-flood pass raised cells that could not drain to the edge of the window. A raised cell sits 1 mm above the spill already reached. That adjustment lets a path leave an enclosed low area. The API reports those cells as modified. They are model adjustments, not observed water. This window has 45,553 raised cells.

Flow direction is D8 steepest descent on that conditioned surface. Each cell stores an index into its eight neighbours, or −1 when it has no downhill neighbour inside the window. The running API does not recompute this. It loads the arrays in `data/processed/grid/` and walks the stored indexes.

A click is assigned to the DEM cell whose centre is nearest. The path is the chain of cell centres from that cell. Path length is the sum of the D8 step lengths, not the straight line from the start to the end. Reaching an outlet means the calculated path reached the edge of the study window.

The server starts only if the loaded grid still matches the feasibility checks: the window shape, Hamirpur near 765.9 m, 45,553 raised cells, a largest upstream area near 301.73 km², and the known hillside trace ending at 451.5 m.

## Facility connectivity

Facilities come from the OpenStreetMap extract in `feasibility/data/osm_kunah.json`. The categories are the amenity tags `school`, `college`, `hospital`, and `clinic`. This extract has 42 places: 3 schools, 3 colleges, 27 hospitals, and 9 clinics. `verified` is false on every place.

When the API starts, it traces each facility once on the stored flow directions. A place is connected to the selected hillside only when that stored chain shares a cell with the selected path. Nearness on the map is not the rule. The meeting cell is the shared cell farthest upstream, and the reported distance is the path length from the clicked cell to that meeting cell.

On the demo hillside below, 29 facilities meet the path and 13 do not. GSS School, Tauni Devi meets it. DAV School Tauni Devi does not, even though it is closer to the line than some connected hospitals.

## Waterway pinpoint

The same trace can mark one mapped waterway. The rule is the first run of three consecutive drainage cells that are all within 60 m of the same OpenStreetMap river or stream, and only once the first of those cells drains at least 50 km². If several ways qualify at that cell, the closer one is kept.

The marker is that drainage cell’s centre. The path is not moved onto the mapped line, shortened, or extended. The panel reports the name when OpenStreetMap has one, the way id, the distance along the selected path, the gap in metres, and the upstream area. In this extract the only named waterway is the Beas. Kunah Khad itself is unnamed.

On the demo hillside the marker is unnamed stream way 284637232, at 31.63875° N, 76.54736° E, about 10.7 km along the path, about 18 m from the mapped line, with about 104 km² upstream. The Beas is farther downstream and is not this marker.

If no run qualifies, the panel says: “No mapped waterway connection was identified.” That means this incomplete map had no sustained match on a channel that large. It does not mean no stream exists.

## Data sources and limitations

- Elevation: Copernicus WorldDEM-30, processed into `data/processed/grid/`. The citation and the sentence “Copernicus organisations are not liable for this use and do not endorse the project” are shown in the page footer.
- Places and waterways: OpenStreetMap, © OpenStreetMap contributors, ODbL, from `feasibility/data/osm_kunah.json` (extract timestamp 2026-12-14). The basemap tiles are also OpenStreetMap and need a network connection.
- The original GeoTIFF, `feasibility/data/copernicus_glo30_N31_E076.tif`, is not included in the public submission. The API serves the processed grids and does not open that tile.

Important limits:

- The elevation cells are about 30 m. The surface includes trees and roofs. It is not a surveyed channel.
- Conditioning changed the model so enclosed lows could drain. Those changes are not observed water.
- OpenStreetMap facilities and waterways are incomplete and are not independently verified. Names and categories are the mapped tags, including incomplete names and the spelling in the extract.
- About 23% of cells that drain at least 50 km² in the feasibility comparison were farther than 60 m from a mapped line. A missing pinpoint is not proof that no stream exists.
- The 60 m gap is a tolerance around cell centres. It is not a measured point where water enters a river.
- The tool does not predict floods, depth, arrival time, or safety.

## Installation

Python 3.12 or newer. The pinned `tifffile` release does not install on older Python. This project was tested on Python 3.14.

Node.js 20.19 or later on the 20 release line, or Node.js 22.12 or later. That is the range Vite 7 accepts. Node.js 21 is outside it.

From the repository root:

```text
python -m pip install -r requirements.txt
cd web
npm install
```

`requirements.txt` installs the API packages and the Python test packages. Serving the API uses the processed grids already in `data/processed/grid/`. It does not need the original GeoTIFF. Rebuilding those grids with `python -m hydrology.precompute` also needs Pillow and the local tile.

## Run the application

Use two terminals. Start the API first, from the repository root:

```text
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Then start the frontend:

```text
cd web
npm run dev
```

Open http://localhost:5173/. The dev server proxies `/api` and `/health` to port 8000. `npm run build` writes a static bundle and does not include that proxy.

## Demo

Click inside the dashed study window at:

**31.69819° N, 76.60486° E**

That is the prepared hillside. The tests use the cell centre 31.6981944444° N, 76.6048611111° E. The click snaps to the DEM cell that contains the point. Expect a path of 1,453 cells, from about 965.9 m down to 451.5 m, 29 connected facilities, 13 that do not meet the path, and the waterway marker described above.

A click outside the dashed window does not replace that path.

## Tests

A fresh clone can run the suite from the repository root:

```text
python -m pytest tests
```

That command runs the synthetic terrain tests and the tests that load `data/processed/grid/` and `feasibility/data/osm_kunah.json`. Those checks cover path length, API errors, facility connectivity, and the waterway pinpoint, including the known hillside. The API also refuses to start when the committed grids miss the stored acceptance figures.

One test, `tests/test_grid_matches_study.py`, is different. It reads `feasibility/data/copernicus_glo30_N31_E076.tif`, repeats priority flood and D8, and compares the new result with the published figures: window shape, Hamirpur elevation, raised-cell count, largest upstream area, the known hillside trace, and the lift statistics. The tile is not in the public repository. Without it, pytest skips that test and prints the reason. The skip does not change the figures or the other tests.

When the tile is available, put it at that path and run the same command. The full-tile test then runs instead of being skipped. To run only that check:

```text
python -m pytest tests/test_grid_matches_study.py
```

To write a new `data/processed/grid/` from the tile, install Pillow and run `python -m hydrology.precompute` from the repository root. That command keeps the existing grids unless the same acceptance checks pass.

Frontend tests, from `web`:

```text
npm test
```

The frontend suite calls the API at `http://127.0.0.1:8000`, using `web/.env.test`. If nothing is already healthy on that port, the test setup starts the API and stops it afterward. It uses the processed grids, not the GeoTIFF. A production check of the bundle is:

```text
cd web
npm run build
```

## License

The application source code is licensed under the MIT License. The terms are in `LICENSE`, copyright 2026 Naitik Verma.

OpenStreetMap data remains subject to the Open Database License (ODbL). That includes `feasibility/data/osm_kunah.json` and the basemap tiles.

Copernicus-derived elevation data retains its applicable source terms and attribution. The processed grids in `data/processed/grid/` keep the citation in `meta.json`, and the page footer states that Copernicus organisations are not liable for this use and do not endorse the project.

The MIT license does not relicense these third-party datasets.

## Further reading

- `LICENSE` is the MIT license for the application source code.
- `API.md` is the HTTP contract.
- `APPLICATION_ARCHITECTURE.md` describes the implemented local application.
- `DOWNSTREAM_FEASIBILITY_REPORT.md` is the elevation study behind the GO decision.
- `HYDROLOGY_VALIDATION.md` records the grid checks.
