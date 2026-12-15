"""Geographic window and metre scale for the Copernicus GLO-30 tile.

The reader uses the GeoTIFF model tie point, the same reading that placed
Hamirpur near 766 m. Pixel centres sit half a pixel inside the upper-left corner.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import tifffile

from hydrology.constants import BASIN, PAD, PIXEL_DEG


def meters_per_degree(lat_deg: float) -> tuple[float, float]:
    lat = math.radians(lat_deg)
    m_lat = (
        111132.92
        - 559.82 * math.cos(2 * lat)
        + 1.175 * math.cos(4 * lat)
        - 0.0023 * math.cos(6 * lat)
    )
    m_lon = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat)
    return m_lat, m_lon


def load_dem_window(
    dem_path: Path,
    basin: dict | None = None,
    pad: float = PAD,
) -> dict:
    """Clip a Copernicus tile to the basin plus pad.

    ModelPixelScale must be 1 arc-second. ModelTiepoint (I, J) = (0, 0) is the
    upper-left corner of pixel (0, 0), not the pixel centre.
    """
    extent = BASIN if basin is None else basin
    page = tifffile.TiffFile(dem_path).pages[0]
    scale = page.tags["ModelPixelScaleTag"].value
    tie = page.tags["ModelTiepointTag"].value
    if abs(scale[0] - PIXEL_DEG) > 1e-12 or abs(scale[1] - PIXEL_DEG) > 1e-12:
        raise RuntimeError(f"unexpected pixel scale {scale}")
    origin_lon = float(tie[3])
    origin_lat = float(tie[4])
    full = page.asarray()
    south = extent["south"] - pad
    north = extent["north"] + pad
    west = extent["west"] - pad
    east = extent["east"] + pad
    col0 = int(math.floor((west - origin_lon) / PIXEL_DEG))
    col1 = int(math.ceil((east - origin_lon) / PIXEL_DEG))
    row0 = int(math.floor((origin_lat - north) / PIXEL_DEG))
    row1 = int(math.ceil((origin_lat - south) / PIXEL_DEG))
    col0 = max(0, col0)
    row0 = max(0, row0)
    col1 = min(full.shape[1], col1)
    row1 = min(full.shape[0], row1)
    window = np.array(full[row0:row1, col0:col1], dtype=np.float64)
    return {
        "z": window,
        "row0": row0,
        "col0": col0,
        "origin_lon": origin_lon,
        "origin_lat": origin_lat,
        "full_shape": list(full.shape),
        "south": south,
        "north": north,
        "west": west,
        "east": east,
    }


def cell_centers(meta: dict) -> tuple[np.ndarray, np.ndarray]:
    rows, cols = meta["z"].shape
    rr = np.arange(rows) + meta["row0"]
    cc = np.arange(cols) + meta["col0"]
    lat = meta["origin_lat"] - (rr + 0.5) * PIXEL_DEG
    lon = meta["origin_lon"] + (cc + 0.5) * PIXEL_DEG
    return lat, lon


def lonlat_to_rc(meta: dict, lon: float, lat: float) -> tuple[int, int]:
    """Row and column of the DEM cell whose centre is nearest this coordinate."""
    col = int(round((lon - meta["origin_lon"]) / PIXEL_DEG - 0.5)) - meta["col0"]
    row = int(round((meta["origin_lat"] - lat) / PIXEL_DEG - 0.5)) - meta["row0"]
    return row, col


def cell_metres(meta: dict) -> tuple[float, float, float, float]:
    """North-south length, east-west length, cell area, and the latitude used.

    Lengths are evaluated once at the centre of the clipped window, matching
    the feasibility run. The grid is not resampled into a projected CRS.
    """
    lat0 = float((meta["south"] + meta["north"]) / 2)
    m_lat, m_lon = meters_per_degree(lat0)
    dy = m_lat * PIXEL_DEG
    dx = m_lon * PIXEL_DEG
    return dy, dx, dy * dx, lat0
