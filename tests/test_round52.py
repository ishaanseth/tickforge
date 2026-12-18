"""Round 52: plain momentum in stock futures."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r52  # noqa: E402


def here(rets: np.ndarray, t: int) -> Any:
    return SimpleNamespace(c=SimpleNamespace(cash={"A": rets}), t=t)


def test_window_skips_the_latest_month(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r52, "WINDOW", 10)
    monkeypatch.setattr(r52, "SKIP", 3)
    rets = np.full(30, 0.01)
    rets[27:] = 0.5  # the skipped days
    t = 29
    assert r52.momentum(here(rets, t), "A", {}) == pytest.approx(1.01**10 - 1.0)
    assert math.isnan(r52.momentum(here(rets, 11), "A", {}))  # needs 10 days ending at day 8
    assert math.isfinite(r52.momentum(here(rets, 12), "A", {}))
    assert math.isnan(r52.momentum(here(rets, t), "B", {}))


def test_missing_days(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r52, "WINDOW", 10)
    monkeypatch.setattr(r52, "SKIP", 3)
    rets = np.full(30, 0.01)
    rets[20:22] = np.nan  # 2 of 10 missing, 80% left
    assert r52.momentum(here(rets, 29), "A", {}) == pytest.approx(1.01**8 - 1.0)
    rets[22] = np.nan  # 3 missing
    assert math.isnan(r52.momentum(here(rets, 29), "A", {}))


def test_bar() -> None:
    assert r52.N_TESTS52 == 116
    assert pytest.approx(0.05 / 116) == r52.ALPHA52
    assert (r52.WINDOW, r52.SKIP) == (231, 21)
