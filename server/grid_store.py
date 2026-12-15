"""Load the precomputed Kunah grids once and keep them in memory."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

from hydrology.constants import HAMIRPUR_LAT, HAMIRPUR_LON, HILLSIDE_LAT, HILLSIDE_LON
from hydrology.d8 import trace_from
from hydrology.facilities import DEFAULT_OSM_PATH, FacilityCatalog, load_osm_catalog
from hydrology.waterways import WaterwayIndex, load_osm_waterways
from hydrology.grid import lonlat_to_rc
from hydrology.study import (
    AREA_TOLERANCE_KM2,
    EXPECTED_HAMIRPUR_M,
    EXPECTED_MAX_AREA_KM2,
    EXPECTED_RAISED,
    EXPECTED_SHAPE,
    EXPECTED_TRACE_END_M,
    HAMIRPUR_TOLERANCE_M,
    MIN_TRACE_CELLS,
    REPO,
    TRACE_END_TOLERANCE_M,
)

DEFAULT_GRID_DIR = REPO / "data" / "processed" / "grid"
_LOG = logging.getLogger(__name__)


class GridStore:
    """In-memory copy of the conditioned D8 products.

    A request reads these arrays. It does not run priority flood or D8 again.
    """

    def __init__(self) -> None:
        self.ready = False
        self.detail = "grid_not_loaded"
        self.elevation: np.ndarray | None = None
        self.lift: np.ndarray | None = None
        self.flow: np.ndarray | None = None
        self.upstream: np.ndarray | None = None
        self.meta: dict | None = None
        self.origin_lat = 0.0
        self.origin_lon = 0.0
        self.row0 = 0
        self.col0 = 0
        self.south = 0.0
        self.north = 0.0
        self.west = 0.0
        self.east = 0.0
        self.dy = 0.0
        self.dx = 0.0
        self.cell_area_m2 = 0.0
        self.cells_raised = 0
        self.max_upstream_area_km2 = 0.0
        self.citation = ""
        self.dem = ""
        self.mask_path: Path | None = None
        self.facility_catalog: FacilityCatalog | None = None
        self.facility_detail = "facilities_not_loaded"
        self.waterways: WaterwayIndex | None = None
        self.waterway_detail = "waterways_not_loaded"
        self.latitude_deg = 0.0

    def load(self, directory: Path | None = None) -> bool:
        """Read the processed grids. On failure the store stays unavailable."""
        self._clear()
        grid_dir = DEFAULT_GRID_DIR if directory is None else directory
        try:
            self._read(grid_dir)
            self._check_acceptance()
        except Exception as exc:
            self._clear()
            self.detail = str(exc)
            return False
        self.ready = True
        self.detail = ""
        self._load_facilities()
        self._load_waterways()
        return True

    def _clear(self) -> None:
        self.ready = False
        self.detail = "grid_not_loaded"
        self.elevation = None
        self.lift = None
        self.flow = None
        self.upstream = None
        self.meta = None
        self.mask_path = None
        self.facility_catalog = None
        self.facility_detail = "facilities_not_loaded"
        self.waterways = None
        self.waterway_detail = "waterways_not_loaded"

    def _read(self, grid_dir: Path) -> None:
        import json

        meta_path = grid_dir / "meta.json"
        if not meta_path.is_file():
            raise FileNotFoundError(f"missing {meta_path}")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if not meta.get("acceptance_passed"):
            raise RuntimeError("processed grid meta does not record a passed acceptance check")
        elevation = np.load(grid_dir / "elevation.npy")
        lift = np.load(grid_dir / "lift.npy")
        flow = np.load(grid_dir / "flow_dir.npy")
        upstream = np.load(grid_dir / "upstream_cells.npy")
        if not (elevation.shape == lift.shape == flow.shape == upstream.shape):
            raise RuntimeError("processed grids do not share one shape")
        bounds = meta["bounds"]
        self.meta = meta
        self.elevation = elevation
        self.lift = lift
        self.flow = flow
        self.upstream = upstream
        self.origin_lat = float(meta["origin_lat"])
        self.origin_lon = float(meta["origin_lon"])
        self.row0 = int(meta["row0"])
        self.col0 = int(meta["col0"])
        self.south = float(bounds["south"])
        self.north = float(bounds["north"])
        self.west = float(bounds["west"])
        self.east = float(bounds["east"])
        self.dy = float(meta["cell_height_m"])
        self.dx = float(meta["cell_width_m"])
        self.cell_area_m2 = float(meta["cell_area_m2"])
        self.latitude_deg = float(meta.get("latitude_for_metres") or (self.south + self.north) / 2.0)
        self.citation = str(meta.get("citation", ""))
        self.dem = str(meta.get("dem", ""))
        mask = grid_dir / "filled_mask.png"
        self.mask_path = mask if mask.is_file() else None

    def _check_acceptance(self) -> None:
        """Refuse to serve a grid that misses the feasibility checks."""
        if self.elevation is None or self.lift is None or self.flow is None or self.upstream is None:
            raise RuntimeError("processed grids were not read")
        shape = self.elevation.shape
        if shape != EXPECTED_SHAPE:
            raise RuntimeError(f"window shape {shape} does not match {EXPECTED_SHAPE}")
        raised = int(np.count_nonzero(self.lift > 0))
        if raised != EXPECTED_RAISED:
            raise RuntimeError(f"raised cells {raised} does not match {EXPECTED_RAISED}")
        self.cells_raised = raised
        hr, hc = lonlat_to_rc(self._geo(), HAMIRPUR_LON, HAMIRPUR_LAT)
        if not self.in_grid(hr, hc):
            raise RuntimeError("Hamirpur node snaps outside the loaded window")
        hamirpur_m = float(self.elevation[hr, hc])
        if abs(hamirpur_m - EXPECTED_HAMIRPUR_M) > HAMIRPUR_TOLERANCE_M:
            raise RuntimeError(f"Hamirpur elevation {hamirpur_m} m is outside the accepted range")
        max_area = float(self.upstream.max()) * self.cell_area_m2 / 1e6
        if abs(max_area - EXPECTED_MAX_AREA_KM2) > AREA_TOLERANCE_KM2:
            raise RuntimeError(f"largest upstream area {max_area} km² is outside the accepted range")
        self.max_upstream_area_km2 = max_area
        if int(self.flow.min()) < -1 or int(self.flow.max()) > 7:
            raise RuntimeError("flow direction codes are outside -1..7")
        sr, sc = lonlat_to_rc(self._geo(), HILLSIDE_LON, HILLSIDE_LAT)
        if not self.in_grid(sr, sc):
            raise RuntimeError("known hillside start snaps outside the loaded window")
        traced = trace_from(self.flow, sr, sc)
        end_m = float(self.elevation[traced[-1]])
        if len(traced) <= MIN_TRACE_CELLS or abs(end_m - EXPECTED_TRACE_END_M) > TRACE_END_TOLERANCE_M:
            raise RuntimeError(
                f"known hillside trace has {len(traced)} cells and ends at {end_m} m"
            )

    def _load_facilities(self) -> None:
        """Trace mapped facilities on the stored pointers. A failure leaves the grid usable."""
        if self.flow is None or self.elevation is None:
            return
        try:
            self.facility_catalog = load_osm_catalog(DEFAULT_OSM_PATH, self.flow, self.elevation, self._geo())
            self.facility_detail = ""
        except Exception as exc:
            self.facility_catalog = None
            self.facility_detail = str(exc)
            _LOG.error("OpenStreetMap facilities did not load: %s", exc)

    def _load_waterways(self) -> None:
        """Index mapped rivers and streams. A failure leaves drainage traces usable."""
        try:
            self.waterways = load_osm_waterways(DEFAULT_OSM_PATH, self.latitude_deg)
            self.waterway_detail = ""
        except Exception as exc:
            self.waterways = None
            self.waterway_detail = str(exc)
            _LOG.error("OpenStreetMap waterways did not load: %s", exc)

    def _geo(self) -> dict:
        return {
            "origin_lon": self.origin_lon,
            "origin_lat": self.origin_lat,
            "row0": self.row0,
            "col0": self.col0,
        }

    def bounds(self) -> dict:
        return {
            "south": self.south,
            "north": self.north,
            "west": self.west,
            "east": self.east,
        }

    def contains(self, latitude: float, longitude: float) -> bool:
        return self.south <= latitude <= self.north and self.west <= longitude <= self.east

    def in_grid(self, row: int, col: int) -> bool:
        if self.elevation is None:
            return False
        rows, cols = self.elevation.shape
        return 0 <= row < rows and 0 <= col < cols

    def snap(self, latitude: float, longitude: float) -> tuple[int, int]:
        return lonlat_to_rc(self._geo(), longitude, latitude)
