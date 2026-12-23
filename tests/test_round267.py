"""Round 267: implied volatility, gamma, the GEX sign convention, positions and synthetic-future costs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r262
import r265
import r267


def test_iv_matches_round265() -> None:
    k = np.array([19400.0, 20000.0, 20600.0])
    call = np.array([False, True, True])
    sig = np.array([0.18, 0.14, 0.12])
    p = r267.b76_vec(20000.0, k, sig, 5 / 365, call)
    for j in range(3):
        assert np.isclose(p[j], r265.b76_price(20000.0, k[j], sig[j], 5 / 365, bool(call[j])))
    assert np.allclose(r267.iv_vec(p, 20000.0, k, 5 / 365, call), sig, atol=1e-6)
    assert np.isnan(r267.iv_vec(np.array([0.0]), 20000.0, k[:1], 5 / 365, call[:1]))[0]


def test_gamma_is_second_derivative() -> None:
    k, sig, t, h = np.array([20100.0]), np.array([0.15]), 3 / 365, 1.0
    p = [r267.b76_vec(s, k, sig, t, np.array([True]))[0] for s in (20000 - h, 20000.0, 20000 + h)]
    fd = (p[0] - 2 * p[1] + p[2]) / h**2
    assert np.isclose(r267.gamma(20000.0, k, sig, t)[0], fd, rtol=1e-3)


def test_year_frac_counts_to_1530() -> None:
    assert np.isclose(r267.year_frac(20240104, 20240104), 30 / 1440 / 365)
    assert np.isclose(r267.year_frac(20240102, 20240104), (2 + 30 / 1440) / 365)


def _quotes(call_oi: float, put_oi: float, s: float = 20000.0, t: float = 3 / 365) -> pd.DataFrame:
    ks = np.arange(19000, 21001, 50, dtype=float)
    rows = []
    for k in ks:
        for ot, oi in (("CE", call_oi), ("PE", put_oi)):
            px = r267.b76_vec(s, np.array([k]), np.array([0.15]), t, np.array([ot == "CE"]))[0]
            rows.append({"strike": int(k), "option_type": ot, "close": px, "open_interest": oi})
    return pd.DataFrame(rows)


def test_gex_sign_and_cover() -> None:
    g, cover = r267.gex(_quotes(1000.0, 3000.0), 20000.0, 3 / 365)
    assert g < 0  # more put OI: dealers short gamma
    assert cover == 1.0
    g2, _ = r267.gex(_quotes(3000.0, 1000.0), 20000.0, 3 / 365)
    assert g2 > 0
    assert np.isclose(g2, -g)
    q = _quotes(1000.0, 1000.0)
    q = q[~((q["option_type"] == "PE") & (q["strike"] < 20000))]  # puts below spot missing
    _, c = r267.gex(q, 20000.0, 3 / 365)
    assert 0.4 < c < 0.6


def test_iv_fallback_to_other_side() -> None:
    q = _quotes(1000.0, 0.0)
    q.loc[(q["option_type"] == "CE") & (q["strike"] == 19000), "close"] = 0.5  # below intrinsic: no IV of its own
    g, _ = r267.gex(q, 20000.0, 3 / 365)
    g_ref, _ = r267.gex(_quotes(1000.0, 0.0), 20000.0, 3 / 365)
    assert np.isclose(g, g_ref)


def _tab() -> pd.DataFrame:
    return pd.DataFrame(
        {"move": [0.01, -0.01, 0.01, 0.0], "gex": [-1.0, -1.0, 1.0, -1.0], "cover": [1.0, 1.0, 1.0, 1.0],
         "CE_in": [100.0] * 4, "CE_out": [110.0] * 4, "PE_in": [100.0] * 4, "PE_out": [92.0] * 4,
         "s_ret": [20000.0] * 4},
        index=np.array([20240102, 20240103, 20240104, 20240105]),
    )  # fmt: skip


def test_positions() -> None:
    t = _tab()
    assert list(r267.positions(t, "gex")) == [1.0, -1.0, 0.0, 0.0]
    assert list(r267.positions(t, "always")) == [1.0, -1.0, 1.0, 0.0]


def test_daily_pnl_and_costs() -> None:
    t = _tab()
    _, g, _ = r267.daily(t, "gex", gross=True)
    assert np.allclose(g, [18 / 20000, -18 / 20000, 0.0, 0.0])
    _, r, miss = r267.daily(t, "gex")
    c = r262.leg_cost
    long_cost = c(100.0, 75, "buy") + c(110.0, 75, "sell") + c(100.0, 75, "sell") + c(92.0, 75, "buy")
    short_cost = c(100.0, 75, "sell") + c(110.0, 75, "buy") + c(100.0, 75, "buy") + c(92.0, 75, "sell")
    assert np.isclose(r[0], (18 - long_cost) / 20000)
    assert np.isclose(r[1], (-18 - short_cost) / 20000)
    assert miss == 0
    t.loc[20240102, "CE_out"] = np.nan
    d, _, miss = r267.daily(t, "gex")
    assert miss == 1
    assert 20240102 not in d
