"""Round 264: positions follow the thresholds and pay one round trip."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r255
import r264


def test_positions_and_costs() -> None:
    cols = {"pcr": [1.5, 0.5, 1.0, 1.5], "n_ce": [30, 30, 30, 5], "n_pe": [30, 30, 30, 30], "s920": [100.0] * 4,
            "s1515": [101.0] * 4}  # fmt: skip
    tab = pd.DataFrame(cols, index=[20240101, 20240102, 20240103, 20240104])
    _, r = r264.daily(tab, follow=True)
    c = r255.round_trip(r264.SLIP)
    assert np.allclose(r, [0.01 - c, -0.01 - c, 0.0, 0.0])
