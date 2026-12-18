"""Round 40: after a split or bonus issue."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r40  # noqa: E402

from tests.test_round8 import toy  # noqa: E402


def panel(monkeypatch: pytest.MonkeyPatch) -> tuple[r8.Panel, r8.Signals]:
    monkeypatch.setattr(r8, "UNIVERSE", 3)
    monkeypatch.setattr(r40, "HOLDS", (5, 10))
    rng = np.random.default_rng(0)
    rets = rng.normal(0, 0.005, (600, 3))
    rets[404:, 2] = np.nan  # share 2's last close is day 403
    p = toy(rets)
    p.close[400:, 0] /= 2.0  # a 2-for-1 split at day 400 in the raw close; returns are already adjusted
    p.close[420:, 1] /= 5.0  # a 5-for-1 split at day 420
    p.close[400:404, 2] /= 2.0
    p.close[595:, 1] /= 2.0
    p = replace(p, last_traded=np.zeros(0, np.int64))
    return p, r8.signals(p)


def test_ex_date_is_round_8s_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    p, _ = panel(monkeypatch)
    d = p.dates
    assert r40.ex_date(d, p.close, 0, int(d[401]), 2.0) == 400  # Yahoo a day late
    assert r40.ex_date(d, p.close, 1, int(d[420]), 5.0) == 420
    assert r40.ex_date(d, p.close, 0, int(d[300]), 2.0) == -1  # no such drop near day 300


def test_placing_and_the_delisting_loss(monkeypatch: pytest.MonkeyPatch) -> None:
    p, s = panel(monkeypatch)
    d = p.dates
    ev = {
        "INE000": [(int(d[300]), 2.0), (int(d[400]), 2.0)],
        "INE001": [(int(d[420]), 5.0), (int(d[595]), 2.0)],
        "INE002": [(int(d[400]), 2.0)],
    }
    got = r40.place40(p, s, ev)
    assert [(e.isin, e.why) for e in got] == [
        ("INE000", "no ex-date found"),
        ("INE000", ""),
        ("INE001", ""),
        ("INE001", "after the data"),
        ("INE002", ""),
    ]
    a = got[1]
    assert (a.entry, a.exits, a.delist) == (400, {"h5": 405, "h10": 410}, -1)
    assert got[4].delist == 409  # the 6th day after the last close, inside the 10-day hold
    r = r40.book40(replace(p, cost_scale=0.0), got, "h10")
    want = (p.ret[409, 0] - r8.DELIST_LOSS) / 2.0  # share 1 opened at 420
    assert r[409] == pytest.approx(want, abs=1e-6)
    assert r[401] == pytest.approx((p.ret[401, 0] + p.ret[401, 2]) / 2.0, abs=1e-6)
    assert np.isnan(r[:400]).sum() == 0
    assert r[350] == 0.0


def test_bar() -> None:
    assert r40.N_TESTS40 == 104
    assert pytest.approx(0.05 / 104) == r40.ALPHA40
