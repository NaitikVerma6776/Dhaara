"""Priority-flood conditioning and the cells it modifies.

A cell that is lower than or level with the spill already reached is lifted
by EPSILON_M (1 mm) above that spill. Cells above the spill keep their
measured elevation. The window edge is the outlet.
"""

from __future__ import annotations

import heapq

import numpy as np

from hydrology.constants import EPSILON_M, OFFSETS


def priority_flood(z: np.ndarray, epsilon: float = EPSILON_M) -> np.ndarray:
    """Raise cells that cannot drain to the window edge.

    A cell lower than or level with the spill already processed is lifted by
    1 mm above that spill so steepest descent has a defined downhill step.
    Cells already higher than the spill keep their measured elevation.
    """
    rows, cols = z.shape
    filled = z.copy()
    visited = np.zeros(z.shape, dtype=bool)
    heap: list[tuple[float, int, int]] = []

    def push_edge(r: int, c: int) -> None:
        if visited[r, c] or not np.isfinite(z[r, c]):
            return
        visited[r, c] = True
        heapq.heappush(heap, (float(z[r, c]), r, c))

    for r in range(rows):
        push_edge(r, 0)
        push_edge(r, cols - 1)
    for c in range(cols):
        push_edge(0, c)
        push_edge(rows - 1, c)

    while heap:
        elev, r, c = heapq.heappop(heap)
        for dr, dc in OFFSETS:
            nr, nc = r + dr, c + dc
            if nr < 0 or nc < 0 or nr >= rows or nc >= cols:
                continue
            if visited[nr, nc] or not np.isfinite(z[nr, nc]):
                continue
            visited[nr, nc] = True
            if z[nr, nc] <= elev:
                filled[nr, nc] = elev + epsilon
            else:
                filled[nr, nc] = z[nr, nc]
            heapq.heappush(heap, (float(filled[nr, nc]), int(nr), int(nc)))
    return filled


def modified_mask(original: np.ndarray, filled: np.ndarray) -> np.ndarray:
    """Cells whose conditioned elevation is above the measured elevation.

    The comparison threshold is 1e-9 m, the same test used when the feasibility
    run counted 45,553 raised cells. It is not the 1 mm flood epsilon.
    """
    return np.isfinite(original) & (filled > original + 1e-9)


def lift_metres(original: np.ndarray, filled: np.ndarray, raised: np.ndarray) -> np.ndarray:
    """Metres added by conditioning. Unchanged cells are 0, not NaN."""
    lift = np.zeros(original.shape, dtype=np.float64)
    lift[raised] = filled[raised] - original[raised]
    return lift
