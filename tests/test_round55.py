"""Round 55: signal weights learned from past months."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r55  # noqa: E402


def test_centred_ranks_drop_incomplete_rows() -> None:
    out = r55.centred_ranks({"A": [1.0, 3.0], "B": [2.0, 1.0], "C": [math.nan, 2.0], "D": [3.0, 2.0]})
    assert sorted(out) == ["A", "B", "D"]
    assert out["A"].tolist() == pytest.approx([1 / 3 - 0.5, 1.0 - 0.5])
    assert out["D"].tolist() == pytest.approx([1.0 - 0.5, 2 / 3 - 0.5])


def test_slopes_recover_a_linear_rule() -> None:
    rng = np.random.default_rng(0)
    ranks = {f"S{i}": rng.uniform(-0.5, 0.5, 2) for i in range(40)}
    ret = {s: 0.01 + 0.04 * r[0] - 0.02 * r[1] for s, r in ranks.items()}
    b = r55.slopes(ranks, ret)
    assert b is not None
    assert b.tolist() == pytest.approx([0.04, -0.02])
    assert r55.slopes(dict(list(ranks.items())[:5]), ret) is None


def test_weights_use_only_earlier_periods_after_warmup() -> None:
    hist: list[np.ndarray | None] = [np.array([float(k)]) for k in range(r55.WARMUP + 2)]
    hist[3] = None
    ws = r55.learned_weights(hist)
    assert all(w is None for w in ws[: r55.WARMUP + 1])  # one period had no slopes
    w = ws[r55.WARMUP + 1]
    assert w is not None
    assert float(w[0]) == pytest.approx(np.mean([k for k in range(r55.WARMUP + 1) if k != 3]))


def test_bar() -> None:
    assert r55.N_TESTS55 == 119
    assert r55.ALPHA55 < 0.000421
