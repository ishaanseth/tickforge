"""Round 27: round 26's delivery rule at N = 20, tested once."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r27  # noqa: E402


def test_frozen_rule_takes_round_26s_beta_for_its_own_setting() -> None:
    fit = {"grid": [{"n": 10, "beta": 0.5, "t_nw": 0.7, "ann_return": 0.04},
                    {"n": 20, "beta": 0.01, "t_nw": 1.9, "ann_return": 0.09}]}  # fmt: skip
    fz = r27.frozen_from_fit(fit)
    assert fz["n"] == 20
    assert fz["params"] == ["n"]
    assert fz["beta"] == 0.01


def test_bar() -> None:
    assert r27.N_TESTS27 == 91
    assert r27.ALPHA27 == 0.05 / 91
