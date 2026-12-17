"""Round 16: betting against beta with each side scaled to a beta of one."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r16  # noqa: E402

from tests.test_round10 import ctx  # noqa: E402


def test_shrunk_beta_and_side_size() -> None:
    assert r16.shrunk(-1.5) == pytest.approx(0.6 * 1.5 + 0.4)
    assert r16.side_size({"A": -0.5, "B": -1.0}, ["A", "B"]) == pytest.approx(1 / (0.6 * 0.75 + 0.4))
    assert r16.side_size({"A": 2.0}, ["A"]) == pytest.approx(1 / r16.FLOOR)  # a negative beta is floored


def test_book_scales_each_side_and_its_costs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r16, "RULE16", {"window": 60, "n": 1})
    sc = {"LO": -0.5, "M1": -1.0, "M2": -1.1, "HI": -2.0}  # minus beta: LO is bought, HI sold
    held = {"LO": 0.02, "M1": 0.0, "M2": 0.0, "HI": -0.03}

    def fake_scores(*_: Any) -> dict[str, float]:
        return sc

    monkeypatch.setattr(r10, "scores", fake_scores)
    monkeypatch.setattr(r10, "market_by_period", lambda c, ps: {p.month: 0.01 for p in ps})
    c = ctx({"A": [100.0] * 7})
    p = r10.periods10(c)[0]
    run, sizes = r16.run16(c, [p], r10.Moves({p.month: held}))
    cost = r10.side_cost10()
    wl, ws = 1 / (0.6 * 0.5 + 0.4), 1 / (0.6 * 2.0 + 0.4)
    assert sizes[0] == pytest.approx([wl, ws])
    assert run.long[0] == pytest.approx(wl * (0.02 - cost))
    assert run.short[0] == pytest.approx(ws * (0.03 - cost))
    assert run.net[0] == pytest.approx(run.long[0] + run.short[0])
    assert run.skipped == 0


def test_too_few_stocks_skips_the_period(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r10, "scores", lambda *_: {"A": -1.0, "B": -2.0})
    monkeypatch.setattr(r10, "market_by_period", lambda c, ps: {p.month: 0.0 for p in ps})
    c = ctx({"A": [100.0] * 7})
    p = r10.periods10(c)[0]
    run, sizes = r16.run16(c, [p], r10.Moves({p.month: {"A": 0.0, "B": 0.0}}))
    assert run.skipped == 1
    assert run.net[0] == 0.0
    assert r16.mean_sizes(sizes) == {"long": 0.0, "short": 0.0}


def test_bar_and_rule() -> None:
    assert pytest.approx(0.05 / 78) == r16.ALPHA16
    assert r16.RULE16 == {"window": 60, "n": 10}
