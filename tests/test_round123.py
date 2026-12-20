"""Round 123: selling straddles where option buyers have kept losing."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r123  # noqa: E402


class FakeRun:
    """trade(sym, period, short) returns a short straddle whose return is minus the period's number / 100."""

    def __init__(self, missing: set[int]) -> None:
        self.missing = missing

    def trade(self, sym: str, p: Any, short: bool) -> Any:
        return None if p.n in self.missing else SimpleNamespace(ret=-p.n / 100)


def test_the_bar() -> None:
    assert r123.N_TESTS123 == 213
    assert abs(r123.ALPHA123 - 0.05 / 213) < 1e-12


def test_score_skips_the_latest_period_and_needs_eight() -> None:
    ps = [SimpleNamespace(n=j) for j in range(14)]
    # at period 13 the window is periods 1 to 11; the long straddle earned j / 100 in period j
    v = r123.past_score(FakeRun(set()), ps, 13, "ABC")  # type: ignore[arg-type]
    assert math.isclose(v, sum(range(1, 12)) / 11 / 100)
    assert math.isnan(r123.past_score(FakeRun({1, 2, 3, 4}), ps, 13, "ABC"))  # type: ignore[arg-type]
    assert math.isfinite(r123.past_score(FakeRun({1, 2, 3}), ps, 13, "ABC"))  # type: ignore[arg-type]
