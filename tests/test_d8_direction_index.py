"""A northward step must be a direction index, not the no-neighbour sentinel."""

import numpy as np

from hydrology.constants import OFFSETS
from hydrology.d8 import d8, step


def test_due_north_is_a_non_negative_index():
    z = np.array(
        [
            [10.0, 0.0, 10.0],
            [10.0, 5.0, 10.0],
            [10.0, 10.0, 10.0],
        ]
    )
    receiver = d8(z, dy=30.0, dx=26.0)["receiver"]
    code = int(receiver[1, 1])
    assert code >= 0
    assert code != -1
    assert OFFSETS[code] == (-1, 0)
    assert step(receiver, 1, 1) == (0, 1)
