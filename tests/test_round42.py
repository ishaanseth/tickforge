"""Round 42: round 41's score reversed, and the futures-only check."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r42  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402


def test_cheap_score_is_minus_the_basis() -> None:
    c = ctx({"A": [100.0] * 7, "B": [200.0] * 7})
    idea = r42.make_idea({1: {"A": 100.0, "B": 190.0}})
    h = r10.Here(c, 1, 20200109)
    assert idea.score(h, "A", {}) == pytest.approx(-math.log(1.001))
    assert math.isnan(idea.score(h, "B", {}))  # a mismatch stays dropped


def test_futures_only_uses_entry_and_exit_prices_and_falls_back_on_adjustments() -> None:
    c = ctx({"A": [100.0, 100, 100, 105, 108, 110, 110], "B": [100.0, 100, 100, 50, 50, 50, 50]})
    ps = r10.periods10(c)
    moves = r10.Moves({202001: {"A": 0.5, "B": 0.02, "C": 0.03}})
    fo, kept = r42.futures_only(c, ps, moves)
    assert fo.ret[202001]["A"] == pytest.approx(0.10)  # 110 at exit over 100 at entry, not round 10's 0.5
    assert fo.ret[202001]["B"] == 0.02  # halved: a split, so round 10's return
    assert fo.ret[202001]["C"] == 0.03  # no future: round 10's return
    assert kept == 2


def test_passes_needs_the_futures_only_mean_too() -> None:
    main = {"mean_month": 0.01, "years_up": 5, "years": 6, "p_one_sided": 0.0001}
    assert r42.passes42(main, {"mean_month": 0.001})
    assert not r42.passes42(main, {"mean_month": -0.001})
    assert not r42.passes42({**main, "p_one_sided": 0.001}, {"mean_month": 0.001})
    assert r42.ALPHA42 == 0.05 / 106
