"""Round 197: long-term winners against their return-based industry."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r197  # noqa: E402


def test_the_bar() -> None:
    assert r197.N_TESTS197 == 287
    assert abs(r197.ALPHA197 - 0.05 / 287) < 1e-12


def test_scores_are_relative_to_group_peers(monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(1)
    common = [rng.normal(0, 0.02, 250) for _ in range(2)]
    x = np.array([common[k // 4] + rng.normal(0, 0.002, 250) for k in range(8)])
    syms = [f"S{k}" for k in range(8)]
    lr = {s: float(k) for k, s in enumerate(syms)}
    monkeypatch.setattr(r197, "GROUPS", 2)
    out = r197.industry_scores(x, syms, lr)
    assert math.isclose(out["S0"], 0.0 - np.mean([1.0, 2.0, 3.0]))
    assert math.isclose(out["S7"], 7.0 - np.mean([4.0, 5.0, 6.0]))
