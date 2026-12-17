"""Round 4: loading French's regional files, the cost engine, and no look-ahead for every idea."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r4common as c4  # noqa: E402
import r4ideas  # noqa: E402

FIVE = """This file was created using the 202610 Bloomberg database.

,Mkt-RF,SMB,HML,RMW,CMA,RF
19900702,   1.00,   0.10,  -0.20,   0.30,  -0.40,   0.03
19900703,  -1.00,   0.20,   0.20,   0.10,   0.00,   0.03
19900704,   0.50,  -0.10,   0.10,   0.00,   0.10,   0.03
"""
MOM = """This file was created using the 202610 Bloomberg database.

,WML
19900703,   0.70
19900704,  -0.30
19900705,   0.10
"""


def _write(tmp: Path, region: str) -> None:
    f5, fm = c4.files(region)
    for name, body in ((f5, FIVE), (fm, MOM)):
        with zipfile.ZipFile(tmp / name, "w") as z:
            z.writestr(name.replace(".zip", ".csv"), body)


def test_files_names_follow_the_library() -> None:
    assert c4.files("Europe") == ("Europe_5_Factors_Daily_CSV.zip", "Europe_Mom_Factor_Daily_CSV.zip")
    assert c4.files("Asia_Pacific_ex_Japan")[1] == "Asia_Pacific_ex_Japan_MOM_Factor_Daily_CSV.zip"


def test_load4_keeps_common_days_and_orders_factors(tmp_path: Path) -> None:
    for r in c4.REGIONS:
        _write(tmp_path, r)
    d = c4.load4(tmp_path)
    assert d.dates.tolist() == [19900703, 19900704]
    assert d.mkt.shape == (2, 3)
    assert d.fac.shape == (2, 15)
    assert d.na.shape == (2, 5)
    np.testing.assert_allclose(d.fac[0, :5], [0.002, 0.002, 0.001, 0.0, 0.007])
    assert d.mkt[1, 2] == pytest.approx(0.005)


def test_load4_says_which_file_is_missing(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="Europe_5_Factors_Daily"):
        c4.load4(tmp_path)


def test_hold4_charges_trading_and_holding_costs() -> None:
    ret = np.zeros((6, 2))
    w = np.array([[1.0, -0.5], [0.0, -0.5]])
    out = c4.hold4(ret, np.array([0, 2]), w, np.array([0.001, 0.002]), np.array([0.021, 0.042]))
    assert np.isnan(out[0])
    assert out[1] == pytest.approx(-(0.001 + 0.001) - (0.021 + 0.021) / 21)
    assert out[2] == pytest.approx(-(0.021 + 0.021) / 21)
    assert out[3] == pytest.approx(-0.001 - 0.021 / 21)


def _data(seed: int = 1, months: int = 50) -> c4.Data4:
    rng = np.random.default_rng(seed)
    dates = np.array([(1990 + m // 12) * 10000 + (m % 12 + 1) * 100 + d for m in range(months) for d in range(1, 22)])
    n = len(dates)
    return c4.Data4(
        dates=dates,
        mkt=rng.normal(0.0004, 0.01, (n, 3)),
        fac=rng.normal(0.0002, 0.006, (n, 15)),
        na=rng.normal(0.0002, 0.006, (n, 5)),
    )


POINTS: dict[str, dict[str, Any]] = {
    "tsmom": {"L": 3, "N": 21},
    "facmom": {"L": 6, "mode": "ls"},
    "gated": {"G": 12, "N": 63},
    "usled": {"L": 5, "R": 5},
}


@pytest.mark.parametrize("name", list(POINTS))
def test_no_look_ahead(name: str) -> None:
    fn = r4ideas.IDEAS[name][1]
    d = _data()
    base = fn(d, POINTS[name])
    t = 700
    for arr in ("mkt", "fac", "na"):
        getattr(d, arr)[t + 1 :] = 0.5
    later = fn(d, POINTS[name])
    np.testing.assert_allclose(later[: t + 1], base[: t + 1], equal_nan=True)
    assert np.isfinite(base[t])


def test_usled_ignores_the_us_return_of_the_decision_day() -> None:
    d = _data()
    p = POINTS["usled"]
    base = r4ideas.usled(d, p)
    t = 500  # a decision day: 500 = 5 + 99 * 5
    d.na[t] += 0.3
    np.testing.assert_allclose(r4ideas.usled(d, p)[: t + 2], base[: t + 2], equal_nan=True)


def test_grid_sizes_match_the_plan() -> None:
    assert {k: len(v[0]) for k, v in r4ideas.IDEAS.items()} == {"tsmom": 6, "facmom": 6, "gated": 6, "usled": 6}
    assert pytest.approx(0.05 / 18) == c4.ALPHA4
