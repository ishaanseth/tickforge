"""Round 11: the build-up rule reversed and short-term reversal in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r11  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402


def test_reversal_is_minus_the_move_and_filters_on_open_interest() -> None:
    c = ctx({"A": [90.0, 100.0, 100, 100, 100, 100, 100]})
    h = r10.Here(c, 1, 20200109)
    move = 100 / 90 - 1
    assert r11.reversal(h, "A", {"days": 1, "oi": "any"}) == pytest.approx(-move)
    assert r11.reversal(h, "A", {"days": 1, "oi": "up"}) == pytest.approx(-move)  # ctx's open interest rises
    assert math.isnan(r11.reversal(h, "A", {"days": 1, "oi": "down"}))
    c.fut[1]["A"][:, 4] = 1.0  # open interest fell
    assert math.isnan(r11.reversal(h, "A", {"days": 1, "oi": "up"}))
    assert r11.reversal(h, "A", {"days": 1, "oi": "down"}) == pytest.approx(-move)
    assert math.isnan(r11.reversal(h, "A", {"days": 5, "oi": "any"}))  # not enough history


def test_the_fixed_rule_is_round_10s_build_up_turned_around() -> None:
    c = ctx({"A": [90.0, 100.0] + [100.0] * 5, "B": [110.0, 100.0] + [100.0] * 5})
    h = r10.Here(c, 1, 20200109)
    q = r11.IDEAS11[r11.FIXED].grid
    assert q == [{"days": 5, "oi": "up", "n": 10}]
    for s in ("A", "B"):
        assert r11.reversal(h, s, {"days": 1, "oi": "up"}) == pytest.approx(-r10.oi_buildup(h, s, {"days": 1}))


def test_grid_and_bar() -> None:
    assert sum(len(i.grid) for i in r11.IDEAS11.values()) == 5
    assert set(r11.WITHDRAWN) == {"unwinding"}
    assert pytest.approx(0.05 / 66) == r11.ALPHA11
    st = {"mean_month": 0.01, "years_up": 4, "years": 6, "p_one_sided": 0.0007}
    assert r10.passes10(st, r11.ALPHA11)
    assert not r10.passes10({**st, "p_one_sided": 0.0008}, r11.ALPHA11)
    assert r10.passes10({**st, "p_one_sided": 0.0008})  # round 10's own bar is unchanged


def test_freeze_takes_the_fixed_rule_as_written_and_others_only_if_they_qualify() -> None:
    row = {"days": 5, "oi": "up", "n": 10, "beta": 0.1, "sharpe": -1.0, "t_nw": -2.0, "ann_return": -0.2}
    fixed = r11.freeze(r11.FIXED, {"grid": [row], "frozen": None})
    assert fixed is not None
    assert fixed["n"] == 10
    assert fixed["beta"] == 0.1
    assert r11.freeze("reversal5", {"grid": [row], "frozen": None}) is None
