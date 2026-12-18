"""Round 37: shares dropped from the Nifty 50."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r35  # noqa: E402
import r37  # noqa: E402

NOTICE = """
These changes shall become effective from March
31, 2017 (close of March 30, 2017).

1)         NIFTY 50 Index

The following companies are being excluded:

     Sr.
                                Company Name                         Symbol
     No.
      1     Bharat Heavy Electricals Ltd.                        BHEL

The following companies are being included:

      1     Indian Oil Corporation Ltd.                          IOC

2)         NIFTY Next 50 Index

The following companies are being excluded:

    1     Indian Oil Corporation Ltd.               IOC
"""


def test_deletions_read_only_the_nifty_50_exclusions_and_merge_repeats() -> None:
    later = NOTICE.replace("March\n31, 2017", "April\n7, 2017")
    dels = r37.deletions([(20170301, "b.pdf", later), (20170216, "a.pdf", NOTICE)])
    assert [(a.announced, a.effective, a.symbol, a.notice) for a in dels] == [(20170216, 20170407, "BHEL", "a.pdf")]


def toy(rets: np.ndarray) -> r8.Panel:
    n, m = rets.shape
    d = np.datetime64("2010-01-01") + np.arange(n * 2)
    d = d[np.is_busday(d)][:n]
    dates = np.array([int(str(x).replace("-", "")) for x in d])
    close = 100.0 * np.cumprod(1.0 + np.nan_to_num(rets), axis=0)
    close[np.isnan(rets)] = np.nan
    z = np.zeros(n)
    return r8.Panel(dates, [f"INE{j:03d}" for j in range(m)], close, np.nan_to_num(rets).astype(np.float32),
                    np.ones((n, m), np.float32), np.ones((n, m), bool), np.full((n, m), 0.5, np.float32),
                    np.ones(n, bool), z, z, np.zeros(0, np.int64))  # fmt: skip


def test_placing_deletions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r37, "PRIOR_DAYS", 5)
    monkeypatch.setattr(r37, "MIN_PRIOR", 4)
    monkeypatch.setattr(r37, "HOLDS", (2, 4))
    rets = np.zeros((30, 3))
    rets[14:, 1] = np.nan  # share 1 stops trading after close 13
    p = toy(rets)
    d = p.dates
    dels = [
        r35.Addition(int(d[8]), int(d[12]), "A Ltd.", "AAA", "x.pdf"),  # sell-close 11, exits 13 and 15
        r35.Addition(int(d[8]), int(d[12]), "B Ltd.", "BBB", "x.pdf"),
        r35.Addition(int(d[2]), int(d[6]), "C Ltd.", "AAA", "x.pdf"),
        r35.Addition(int(d[8]), int(d[28]), "D Ltd.", "AAA", "x.pdf"),
        r35.Addition(int(d[8]), int(d[12]), "E Ltd.", None, "x.pdf"),
    ]
    cols = {(int(d[8]), "AAA"): 0, (int(d[8]), "BBB"): 1, (int(d[2]), "AAA"): 0}
    ev = r37.place37(p, dels, cols)
    assert [e.why for e in ev] == ["", r37.STOPPED, "too little trading before", "after the data", "no symbol"]
    assert (ev[0].entry, ev[0].exits) == (11, {"h2": 13, "h4": 15})
    r = r35.book35(replace(p, cost_scale=0.0), ev, "h2")
    assert np.allclose(np.nan_to_num(r), 0.0)


def test_bar() -> None:
    assert r37.N_TESTS37 == 101
    assert pytest.approx(0.05 / 101) == r37.ALPHA37
