"""Round 265: implied volatility round trip, expiry choice, positions and costs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r255
import r265


def test_iv_round_trip() -> None:
    for call, k in ((True, 20600.0), (False, 19400.0)):
        p = r265.b76_price(20000.0, k, 0.14, 5 / 365, call)
        assert abs(r265.iv(p, 20000.0, k, 5 / 365, call) - 0.14) < 1e-6
    assert np.isnan(r265.iv(0.0, 20000.0, 20600.0, 5 / 365, True))


def test_pick_expiry() -> None:
    cal = np.array([20240101, 20240102, 20240103, 20240104, 20240105, 20240108, 20240109, 20240110, 20240111])
    exps = [20240104, 20240111, 20240118]
    assert r265.pick_expiry(20240102, exps, cal) == [20240104]  # Wed, Thu left
    assert r265.pick_expiry(20240103, exps, cal) == [20240111]  # only Thu left
    assert r265.pick_expiry(20240104, exps, cal) == [20240111]  # expiry day
    assert r265.pick_expiry(20240111, exps, cal) == [20240118]  # past the calendar's end counts as far


def test_nearest_leg_tolerance() -> None:
    q = pd.DataFrame({"strike": [19400, 19500, 20600], "option_type": ["PE", "PE", "CE"], "close": [10.0, 15.0, 8.0]})
    assert r265.nearest_leg(q, 20000.0, 0.97, "PE") == (19400.0, 10.0)
    assert r265.nearest_leg(q, 20000.0, 1.03, "CE") == (20600.0, 8.0)
    assert r265.nearest_leg(q, 21000.0, 1.03, "CE") is None  # 20600 is far from 21630


def test_positions_and_costs() -> None:
    # 60 quiet days of skew, then a spike (z > 1: short under "paper"), held two days, then back to flat
    skew = [0.02 + 0.001 * (i % 2) for i in range(60)] + [0.05, 0.05, 0.02, 0.02]
    px = [100.0] * 60 + [100.0, 99.0, 98.0, 98.0]
    tab = pd.DataFrame({"skew": skew, "s1515": px}, index=np.arange(20240101, 20240101 + 64))
    z = r265.zscore(tab["skew"])
    pos = r265.positions(z, paper=True)
    assert pos[59] == 0
    assert pos[60] == -1
    _, r = r265.daily(tab, paper=True)
    side = r255.round_trip(r265.SLIP) / 2
    assert np.isclose(r[60], 0.01 - side)  # entered short at day 60's close, 100 -> 99
    pos61 = pos[61]
    assert np.isclose(r[61], pos61 * (98 / 99 - 1) - abs(pos61 - pos[60]) * side)
    _, g = r265.daily(tab, paper=True, gross=True)
    assert np.isclose(g[60], 0.01)
    _, rev = r265.daily(tab, paper=False, gross=True)
    assert np.isclose(rev[60], -0.01)
