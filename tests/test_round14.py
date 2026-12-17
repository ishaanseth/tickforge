"""Round 14: Nifty futures on NSE's participant-wise open interest."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r5common as c  # noqa: E402
import r14  # noqa: E402

TEXT = """Participant wise Open Interest (no. of contracts) in Equity Derivatives as on Jan 02, 2019
Client Type,Future Index Long,Future Index Short,Future Stock Long,Future Stock Short\t,Total Long Contracts
Client,"120,000",80000,1,2,3
DII,5000,30000,1,2,3
FII ,60000,90000,1,2,3
Pro,20000,5000,1,2,3
TOTAL,205000,205000,4,8,12
"""


def test_parse_reads_index_futures_of_each_group() -> None:
    got = r14.parse14(TEXT)
    assert got == {"Client": (120000, 80000), "DII": (5000, 30000), "FII": (60000, 90000), "Pro": (20000, 5000)}
    assert r14.parse14("no table here") == {}


def book(days: list[int], fii: list[tuple[float, float]]) -> r14.Book14:
    n = len(days)
    one = np.ones(n)
    return r14.Book14(
        np.array(days, dtype=np.int64),
        {"Client": one, "DII": one, "FII": np.array([a for a, _ in fii]), "Pro": one},
        {"Client": one, "DII": one, "FII": np.array([b for _, b in fii]), "Pro": one},
    )


def test_signals_use_only_earlier_files() -> None:
    b = book([20190101, 20190102, 20190103], [(1, 1), (3, 1), (1, 3)])
    assert r14.before(b, 20190103) == 1  # the file for the day itself comes out after the close
    assert r14.before(b, 20190101) == -1
    assert b.share("FII").tolist() == pytest.approx([0.0, 0.5, -0.5])
    assert r14.vs_median(b.share("FII"), 2, 2) == pytest.approx(-0.75)
    assert math.isnan(r14.vs_median(b.share("FII"), 1, 2))
    assert r14.change(b.net("FII"), 2, 1) == -4.0


def test_sizes_by_mode_and_direction() -> None:
    assert r14.size(0.3, "long_short", flip=False) == 1.0
    assert r14.size(-0.3, "long_short", flip=False) == -1.0
    assert r14.size(-0.3, "long_flat", flip=False) == 0.0
    assert r14.size(0.3, "long_short", flip=True) == -1.0
    assert r14.size(0.3, "long_flat", flip=True) == 0.0
    assert math.isnan(r14.size(math.nan, "long_flat", flip=False))


def test_weekly_positions_follow_the_file_before_each_week_end() -> None:
    days = [20190107, 20190108, 20190109, 20190110, 20190111, 20190114, 20190115, 20190118, 20190121, 20190122]
    n = len(days)
    z = np.zeros(n)
    m = c.Mkt("nifty", np.array(days), 100 + z, z, z, z, np.ones(n), z, np.array([n - 1]), z, z, z, z)
    # FII net long rises through the 10th, then falls; the file of a week-end day is not used that day
    b = book(days, [(1, 1), (2, 1), (3, 1), (4, 1), (0, 9), (0, 9), (0, 10), (9, 0), (9, 0), (9, 0)])
    pos = r14.positions(m, b, "fii_change", {"window": 1, "mode": "long_short"})
    assert np.isnan(pos[:5]).all()
    assert pos[5:8].tolist() == [1.0, 1.0, 1.0]  # set at the 11th's close from the 10th's file
    assert pos[8:].tolist() == [-1.0, -1.0]  # set at the 18th's close from the 15th's file, not the 18th's


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 74) == r14.ALPHA14
    assert sum(len(g) for g in r14.IDEAS14.values()) == 12
    st = {"mean_month": 0.01, "years_up": 5, "years": 8, "p_one_sided": 0.00067}
    assert r14.passes14(st)
    assert not r14.passes14({**st, "p_one_sided": 0.00068})
