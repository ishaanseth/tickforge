"""Round 266: flow from near strikes, a trailing z without today, positions and one round trip."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r255
import r266


def test_day_flow_near_strikes_only() -> None:
    strikes = list(range(9850, 10151, 25))  # 13 strikes, all within 2% of 10000
    rows = [{"strike": k, "option_type": "CE", "volume": 3} for k in strikes]
    rows += [{"strike": k, "option_type": "PE", "volume": 1} for k in strikes]
    rows += [{"strike": 11000, "option_type": "PE", "volume": 1000}]  # far strike: ignored
    out = r266.day_flow(pd.DataFrame(rows), 10000.0)
    assert out["n_ce"] == 13
    assert out["n_pe"] == 13
    assert np.isclose(out["flow"], 0.5)
    few = r266.day_flow(pd.DataFrame(rows[:5] + rows[13:]), 10000.0)
    assert np.isnan(few["flow"])


def test_zscore_excludes_today() -> None:
    flow = pd.Series(np.r_[np.tile([0.0, 1.0], 20), 10.0])
    z = r266.zscore(flow)
    assert np.isnan(z.iloc[29])
    assert np.isfinite(z.iloc[30])
    hist = flow.iloc[:40]
    assert np.isclose(z.iloc[40], (10.0 - hist.mean()) / hist.std(ddof=1))


def test_positions_and_costs() -> None:
    cols = {"z": [1.5, -1.5, 0.5, np.nan], "s1000": [100.0] * 4, "s1515": [101.0] * 4}
    tab = pd.DataFrame(cols, index=[20240101, 20240102, 20240103, 20240104])
    c = r255.round_trip(r266.SLIP)
    _, r = r266.daily(tab, follow=True)
    assert np.allclose(r, [0.01 - c, -0.01 - c, 0.0, 0.0])
    _, r = r266.daily(tab, follow=False)
    assert np.allclose(r, [-0.01 - c, 0.01 - c, 0.0, 0.0])
