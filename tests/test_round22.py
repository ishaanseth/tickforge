"""Round 22: the moon study's rule, frozen from round 21's fit."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r22  # noqa: E402


def test_frozen_takes_the_fixed_rules_beta() -> None:
    fit = {"grid": [{"k": 3, "mode": "long_short", "beta": 0.5}, {"k": 7, "mode": "long_short", "beta": -0.2},
                    {"k": 7, "mode": "long_flat", "beta": 0.9}]}  # fmt: skip
    assert r22.frozen_from_fit(fit) == {"k": 7, "mode": "long_short", "params": ["k", "mode"], "beta": -0.2}


def test_bar() -> None:
    assert pytest.approx(0.05 / 86) == r22.ALPHA22
    assert r22.passes22({"mean_month": 0.01, "years_up": 6, "years": 10, "p_one_sided": 0.0005})
    assert not r22.passes22({"mean_month": 0.01, "years_up": 5, "years": 10, "p_one_sided": 0.0001})
