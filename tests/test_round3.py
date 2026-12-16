"""Round 3: the French-library parser, the holding engine, the statistics and no look-ahead."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import ideas  # noqa: E402
import r3common as c  # noqa: E402

FACTORS = """This file was created using the 202610 CRSP database.

,Mkt-RF,SMB,HML,RF
19990104,  -0.20,   0.10,  -0.05,   0.018
19990105,   1.00,  -0.10,   0.00,   0.018

Copyright 2026 Eugene F. Fama and Kenneth R. French
"""
INDUSTRIES = """This file was created using the 202610 CRSP database.
  Average Value Weighted Returns -- Daily
,Agric,Food ,Soda
19990104,   0.50, -99.99,   1.00
19990105,  -1.00,   2.00,   0.00

  Average Equal Weighted Returns -- Daily
,Agric,Food ,Soda
19990104,   9.00,   9.00,   9.00
19990105,   9.00,   9.00,   9.00
"""


def test_parse_first_table_only() -> None:
    d, h, v = c.parse_table(INDUSTRIES)
    assert d.tolist() == [19990104, 19990105]
    assert h == ["Agric", "Food", "Soda"]
    assert np.isnan(v[0, 1])
    assert v[1, 0] == pytest.approx(-0.01)
    assert np.nanmax(v) < 0.05  # the equal-weighted block was not read


def test_load_aligns_files(tmp_path: Path) -> None:
    mom = ",Mom   \n19990104,   0.30\n19990105,  -0.30\n19990106,   1.00\n"
    for key, text in (("factors", FACTORS), ("momentum", mom), ("industries", INDUSTRIES)):
        with zipfile.ZipFile(tmp_path / c.FILES[key], "w") as z:
            z.writestr(c.FILES[key].replace(".zip", ""), text)
    data = c.load(tmp_path)
    assert data.dates.tolist() == [19990104, 19990105]
    (tmp_path / c.FILES["factors"]).unlink()
    (tmp_path / "F-F_Research_Data_Factors_daily.CSV").write_text(FACTORS)
    assert c.load(tmp_path).mkt_rf.tolist() == pytest.approx(data.mkt_rf.tolist())
    names = {"F-F_Research_Data_Factors_daily.CSV", c.FILES["momentum"], c.FILES["industries"]}
    assert set(c.md5s(tmp_path)) == names
    assert data.mkt_rf.tolist() == pytest.approx([-0.002, 0.01])
    assert data.mom.tolist() == pytest.approx([0.003, -0.003])
    assert data.ind.shape == (2, 3)


def test_hold_timing_costs_and_borrow() -> None:
    ret = np.array([[0.01, 0.02], [0.03, -0.01], [0.00, 0.04], [0.02, 0.02]])
    w = np.array([[1.0, -1.0], [0.0, 0.0]])
    out = c.hold(ret, np.array([0, 2]), w, cost=0.001, borrow=0.0)
    assert np.isnan(out[0])  # nothing held before the first decision
    assert out[1] == pytest.approx(0.04 - 0.002)  # trade 2 units on entry
    assert out[2] == pytest.approx(-0.04)
    assert out[3] == pytest.approx(-0.002)  # exit costs, then flat
    b = c.hold(ret, np.array([0]), np.array([[0.0, -1.0]]), cost=0.0, borrow=0.0252)
    assert b[1] == pytest.approx(0.01 - 0.0001)


def test_long_short_and_compound() -> None:
    w = c.long_short(np.array([3.0, np.nan, 1.0, 2.0, 0.0]), 1)
    assert w.tolist() == [1.0, 0.0, 0.0, 0.0, -1.0]
    assert c.long_short(np.array([1.0, np.nan]), 1).tolist() == [0.0, 0.0]
    r = np.array([[0.1, 0.0], [0.1, np.nan]])
    g = c.compound(r, 2, 1)
    assert g[0] == pytest.approx(0.21)
    assert np.isnan(g[1])


def test_newey_west_reduces_to_iid_with_no_lags() -> None:
    x = np.random.default_rng(0).normal(0.1, 1.0, 500)
    t0 = c.newey_west_t(x, lags=0)
    assert t0 == pytest.approx(x.mean() / (x.std() / np.sqrt(len(x))))
    s = c.summarise(np.arange(200001, 200013), np.full(12, 0.01) + np.linspace(-1e-3, 1e-3, 12))
    assert s["years_up"] == 1
    assert s["ann_return"] == pytest.approx(0.12)


def _fake(n_days: int = 900, seed: int = 1) -> c.Data:
    rng = np.random.default_rng(seed)
    days = np.array([19900000 + 100 * (1 + i // 21 % 12) + 10000 * (i // 252) + 1 + i % 21 for i in range(n_days)])
    return c.Data(
        dates=days,
        mkt_rf=rng.normal(0, 0.01, n_days),
        rf=np.zeros(n_days),
        mom=rng.normal(0, 0.01, n_days),
        ind=rng.normal(0, 0.01, (n_days, 20)),
        names=[str(i) for i in range(20)],
    )


@pytest.mark.parametrize(
    ("fn", "p"),
    [
        (ideas.indmom, {"L": 3, "S": 1, "H": 1, "K": 5}),
        (ideas.indrev, {"F": 5, "R": 5, "K": 5}),
        (ideas.rmmom, {"N": 21, "target": 0.1}),
        (ideas.resmom, {"L": 6, "K": 5, "V": 63}),
    ],
)
def test_no_look_ahead(fn: ideas.Fn, p: c.Point) -> None:
    """Changing returns after day t changes no net return on or before day t."""
    a = _fake()
    b = _fake()
    t = 700
    b.ind[t + 1 :] = np.random.default_rng(9).normal(0, 0.05, b.ind[t + 1 :].shape)
    b.mom[t + 1 :] *= -3
    b.mkt_rf[t + 1 :] *= -3
    ra, rb = fn(a, p), fn(b, p)
    np.testing.assert_array_equal(ra[: t + 1], rb[: t + 1])
    assert np.isfinite(ra[t])
    assert not np.allclose(ra[t + 1 :], rb[t + 1 :])


def test_passes_needs_every_condition() -> None:
    base = {"mean_month": 0.01, "years_up": 10, "years": 15, "p_one_sided": c.ALPHA / 2}
    assert c.passes(base)
    assert not c.passes({**base, "years_up": 7})
    assert not c.passes({**base, "p_one_sided": c.ALPHA * 1.1})
    assert not c.passes({**base, "mean_month": -0.001})
