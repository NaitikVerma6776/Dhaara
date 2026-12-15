"""FastAPI application for downstream traces on the precomputed Kunah grid.

Run locally with:

    uvicorn server.main:app --host 127.0.0.1 --port 8000

The process loads the NumPy grids at startup. A request does not recompute them.
"""

from __future__ import annotations

import math
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, BeforeValidator, ConfigDict, model_validator

from server.grid_store import DEFAULT_GRID_DIR, GridStore
from hydrology.facilities import FACILITY_NOTICE
from server.service import study_document, trace_selection

FRONTEND_DIST = Path(__file__).resolve().parents[1] / "web" / "dist"


def _number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("latitude and longitude must be numbers")
    if not math.isfinite(float(value)):
        raise ValueError("latitude and longitude must be finite")
    return float(value)


class TraceRequest(BaseModel):
    """WGS84 coordinate. The cell is the DEM cell that contains this point."""

    model_config = ConfigDict(extra="ignore")
    latitude: Annotated[float, BeforeValidator(_number)]
    longitude: Annotated[float, BeforeValidator(_number)]

    @model_validator(mode="after")
    def geographic_range(self) -> "TraceRequest":
        if not (-90.0 <= self.latitude <= 90.0 and -180.0 <= self.longitude <= 180.0):
            raise ValueError("latitude or longitude is outside the geographic range")
        return self


def _missing_loaded_data(grids: GridStore) -> list[str]:
    """Reasons the processed grids or the OpenStreetMap extract are not usable."""
    missing: list[str] = []
    if not grids.ready or grids.elevation is None:
        missing.append(grids.detail or "grid_not_loaded")
    if grids.facility_catalog is None:
        missing.append(grids.facility_detail or "facilities_not_loaded")
    if grids.waterways is None:
        missing.append(grids.waterway_detail or "waterways_not_loaded")
    return missing


def _mount_frontend(app: FastAPI) -> None:
    """Serve the built React app on the same origin as the API.

    Routes registered above this mount keep priority. A checkout without
    ``web/dist`` still runs the API. The container sets
    ``DOWNSTREAM_REQUIRE_FRONTEND`` so a missing build stops startup.
    """
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
        return
    if os.environ.get("DOWNSTREAM_REQUIRE_FRONTEND") == "1":
        raise RuntimeError(f"frontend build is missing: {index}")


def create_app(grid_dir: Path | None = None, store: GridStore | None = None) -> FastAPI:
    """Build the API. Pass a store to reuse arrays already in memory, as tests do."""

    grids = store if store is not None else GridStore()
    load_from_disk = store is None
    directory = DEFAULT_GRID_DIR if grid_dir is None else grid_dir

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.grids = grids
        if load_from_disk:
            grids.load(directory)
            if os.environ.get("DOWNSTREAM_REQUIRE_DATA") == "1":
                missing = _missing_loaded_data(grids)
                if missing:
                    raise RuntimeError("Required drainage data did not load: " + "; ".join(missing))
        yield

    app = FastAPI(
        title="Downstream",
        summary="Drainage paths for the Kunah Khad window, from the conditioned D8 grid.",
        version="1.0.0",
        lifespan=lifespan,
    )

    @app.exception_handler(RequestValidationError)
    async def invalid_trace_body(request: Request, _exc: RequestValidationError) -> JSONResponse:
        if request.url.path == "/api/trace":
            return JSONResponse({"error": "invalid_coordinates"}, status_code=400)
        return JSONResponse({"error": "invalid_request"}, status_code=400)

    @app.get("/health", tags=["health"])
    def health() -> JSONResponse:
        """Report whether the precomputed grid is loaded and passed its checks."""
        if not grids.ready or grids.elevation is None:
            return JSONResponse(
                {"status": "unavailable", "error": "grid_not_loaded", "acceptance_passed": False},
                status_code=503,
            )
        return JSONResponse(
            {
                "status": "ok",
                "acceptance_passed": True,
                "grid_shape": [int(grids.elevation.shape[0]), int(grids.elevation.shape[1])],
                "cells_raised": grids.cells_raised,
            }
        )

    @app.get("/api/study", tags=["study"])
    def study() -> JSONResponse:
        """Study bounds, cell size, and the limitation sentences for this window."""
        if not grids.ready or grids.elevation is None:
            return JSONResponse({"error": "grid_not_loaded"}, status_code=503)
        return JSONResponse(study_document(grids))

    @app.get("/api/filled-mask", tags=["study"], response_model=None)
    def filled_mask() -> FileResponse | JSONResponse:
        """PNG of cells raised during conditioning. 255 means raised, 0 means unchanged.

        Place the image with the bounds from ``GET /api/study``. The mask is the
        file written by the hydrology precompute.
        """
        if not grids.ready:
            return JSONResponse({"error": "grid_not_loaded"}, status_code=503)
        if grids.mask_path is None:
            return JSONResponse({"error": "grid_not_loaded"}, status_code=503)
        return FileResponse(grids.mask_path, media_type="image/png")

    @app.get("/api/facilities", tags=["facilities"])
    def facilities() -> JSONResponse:
        """Every mapped school, college, hospital, and clinic in the OpenStreetMap extract.

        This is the whole extract, not the places connected to a selected path.
        ``verified`` is false. A place outside the elevation grid is included and
        marked ``outside_study_area`` so it is not given a drainage route.
        """
        if not grids.ready:
            return JSONResponse({"error": "grid_not_loaded"}, status_code=503)
        if grids.facility_catalog is None:
            return JSONResponse(
                {"error": "facilities_not_loaded", "notice": FACILITY_NOTICE},
                status_code=503,
            )
        return JSONResponse(grids.facility_catalog.geojson())

    @app.post("/api/trace", tags=["trace"])
    def trace(body: TraceRequest) -> JSONResponse:
        """Trace downstream from the DEM cell nearest this coordinate.

        The path follows stored D8 direction indexes. Length is the sum of those
        steps in metres. Cells with ``modified: true`` were raised by priority-flood
        conditioning. ``connected_facilities`` lists mapped places whose own
        downstream cells meet this path. The response does not include the full
        elevation grid.
        """
        status, payload = trace_selection(grids, body.latitude, body.longitude)
        return JSONResponse(payload, status_code=status)

    _mount_frontend(app)
    return app


app = create_app()
