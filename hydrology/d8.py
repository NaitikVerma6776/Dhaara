"""Steepest-descent D8, downstream pointers, accumulation, and tracing.

A receiver value is an index into OFFSETS. The value -1 means the cell has
no downhill neighbour. It is not the row offset of north.
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np

from hydrology.constants import OFFSETS


def d8(z: np.ndarray, dy: float, dx: float) -> dict:
    """Steepest-descent D8. A cell with no lower neighbour is a pit or a flat.

    Equal-height neighbours are not used as receivers. Water is not pushed
    across a flat and is not filled out of a depression.
    """
    rows, cols = z.shape
    best = np.full(z.shape, -np.inf)
    second = np.full(z.shape, -np.inf)
    receiver = np.full(z.shape, -1, dtype=np.int16)
    valid = np.isfinite(z)
    dist = [math.hypot(dr * dy, dc * dx) for dr, dc in OFFSETS]

    for k, (dr, dc) in enumerate(OFFSETS):
        src = z[max(0, -dr) : rows - max(0, dr), max(0, -dc) : cols - max(0, dc)]
        dst = z[max(0, dr) : rows - max(0, -dr), max(0, dc) : cols - max(0, -dc)]
        slope = np.full(z.shape, -np.inf)
        view = slope[max(0, -dr) : rows - max(0, dr), max(0, -dc) : cols - max(0, dc)]
        drop = src - dst
        local = np.where(np.isfinite(src) & np.isfinite(dst), drop / dist[k], -np.inf)
        view[:] = local
        better = slope > best + 1e-12
        tie_or_second = (slope > second) & ~better & np.isfinite(slope)
        second = np.where(better, best, np.where(tie_or_second, slope, second))
        receiver = np.where(better, k, receiver)
        best = np.where(better, slope, best)

    pit_or_flat = valid & ~(best > 0)
    equal = np.zeros(z.shape, dtype=bool)
    for dr, dc in OFFSETS:
        src = z[max(0, -dr) : rows - max(0, dr), max(0, -dc) : cols - max(0, dc)]
        dst = z[max(0, dr) : rows - max(0, -dr), max(0, dc) : cols - max(0, -dc)]
        same = np.zeros(z.shape, dtype=bool)
        same[max(0, -dr) : rows - max(0, dr), max(0, -dc) : cols - max(0, dc)] = (
            np.isfinite(src) & np.isfinite(dst) & (np.abs(src - dst) <= 1e-6)
        )
        equal |= same
    flat = pit_or_flat & equal
    depression = pit_or_flat & ~equal
    receiver = np.where(pit_or_flat, np.int16(-1), receiver.astype(np.int16))
    near_tie = valid & (best > 0) & np.isfinite(second) & ((best - second) <= 0.05 * np.maximum(best, 1e-9))
    return {
        "receiver": receiver,
        "best_slope": best,
        "second_slope": second,
        "flat": flat,
        "depression": depression,
        "nodata": ~valid,
        "near_tie": near_tie,
        "dy": dy,
        "dx": dx,
    }


def downstream_pointers(z: np.ndarray, dy: float, dx: float) -> np.ndarray:
    """Direction index of the steepest downhill neighbour, or -1."""
    return d8(z, dy, dx)["receiver"]


def step(receiver: np.ndarray, r: int, c: int) -> tuple[int, int] | None:
    code = int(receiver[r, c])
    if code < 0:
        return None
    dr, dc = OFFSETS[code]
    return r + dr, c + dc


def accumulate(receiver: np.ndarray, mask_ok: np.ndarray) -> np.ndarray:
    """Contributing-cell count. Each valid cell starts at 1, including itself."""
    rows, cols = mask_ok.shape
    acc = np.ones((rows, cols), dtype=np.float64)
    acc[~mask_ok] = 0
    indeg = np.zeros((rows, cols), dtype=np.int32)
    rr, cc = np.nonzero(mask_ok)
    code = receiver[rr, cc]
    flows = code >= 0
    dr = np.array([OFFSETS[int(k)][0] for k in code[flows]], dtype=np.int32)
    dc = np.array([OFFSETS[int(k)][1] for k in code[flows]], dtype=np.int32)
    tr = rr[flows] + dr
    tc = cc[flows] + dc
    inside = (tr >= 0) & (tr < rows) & (tc >= 0) & (tc < cols) & mask_ok[tr, tc]
    np.add.at(indeg, (tr[inside], tc[inside]), 1)
    queue = deque(zip(rr[indeg[rr, cc] == 0].tolist(), cc[indeg[rr, cc] == 0].tolist()))
    seen = 0
    while queue:
        r, c = queue.popleft()
        seen += 1
        nxt = step(receiver, r, c)
        if nxt is None:
            continue
        nr, nc = nxt
        if not (0 <= nr < rows and 0 <= nc < cols) or not mask_ok[nr, nc]:
            continue
        acc[nr, nc] += acc[r, c]
        indeg[nr, nc] -= 1
        if indeg[nr, nc] == 0:
            queue.append((nr, nc))
    if seen != int(mask_ok.sum()):
        raise RuntimeError(f"accumulation did not visit every cell ({seen} vs {int(mask_ok.sum())})")
    return acc


def trace_from(receiver: np.ndarray, row: int, col: int, limit: int = 20000) -> list[tuple[int, int]]:
    """Follow downstream pointers until an outlet, the grid edge, a repeat, or the limit."""
    path = []
    seen = set()
    r, c = row, col
    rows, cols = receiver.shape[:2]
    while (r, c) not in seen and len(path) < limit:
        seen.add((r, c))
        path.append((r, c))
        nxt = step(receiver, r, c)
        if nxt is None:
            break
        r, c = nxt
        if not (0 <= r < rows and 0 <= c < cols):
            break
    return path
