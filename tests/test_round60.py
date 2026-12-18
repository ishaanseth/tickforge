"""Round 60: stock futures away from max pain, fewer and more extreme shares."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r59  # noqa: E402
import r60  # noqa: E402


def test_run_buys_shares_with_max_pain_below() -> None:
    syms = [f"S{i:02d}" for i in range(20)]
    gap = {s: float(i - 10) for i, s in enumerate(syms)}  # S00 has max pain furthest below
    ret = {s: 0.01 if i < 5 else (-0.01 if i >= 15 else 0.0) for i, s in enumerate(syms)}
    ms = [r59.Month59(202101, gap, ret, 0)]
    r = r60.run60(ms, 5, 202101, 202101, scale=0.0)
    assert r["series"] == [[202101, pytest.approx(0.02)]]
    assert r["skipped"] == 0
    assert r60.run60(ms, 10, 202101, 202101)["skipped"] == 1  # 20 shares is fewer than 4 * 10


def test_frozen_parts_and_bar() -> None:
    assert (r60.DAYS60, r60.AWAY, r60.NS) == (1, -1, (5, 10, 20))
    assert r60.N_TESTS60 == 124
    assert abs(r60.ALPHA60 - 0.05 / 124) < 1e-12
