"""Round 88: a learned combination of the stock-futures scores."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r88  # noqa: E402


def test_ranks_are_scaled_and_missing_scores_are_zero() -> None:
    r = r88.ranks({"A": 3.0, "B": 1.0, "C": 2.0}, ["A", "B", "C", "D"])
    assert r.tolist() == [0.5, -0.5, 0.0, 0.0]
    assert r88.N_TESTS88 == 172


def test_predictions_use_only_earlier_periods() -> None:
    pytest.importorskip("sklearn")  # in the "research" extra, which CI leaves out
    n = r88.TRAIN + 2
    days = np.arange(20300101, 20300101 + n)
    syms = [f"S{k}" for k in range(12)]
    fut = [{s: np.zeros((1, 5)) for s in syms} for _ in days]
    c = r10.Ctx10(days, fut, {}, {}, np.zeros(n), expiries=list(range(n)))
    ps = [r10.Period10(i, i, i + 1, 0, 201102 + i) for i in range(n - 1)]
    rng = np.random.default_rng(0)
    tab = {p.month: {"f": {s: float(rng.normal()) for s in syms}} for p in ps}
    rets = {p.month: {s: tab[p.month]["f"][s] for s in syms} for p in ps}
    rets[ps[-1].month] = {s: -v for s, v in rets[ps[-1].month].items()}  # the last period's answer is reversed
    pred = r88.predictions(c, ps, r10.Moves(rets), tab, "ridge")
    last = pred[ps[-1].signal]
    order = sorted(syms, key=lambda s: tab[ps[-1].month]["f"][s])
    assert last[order[-1]] > last[order[0]]  # learned from the past, not the reversed answer
