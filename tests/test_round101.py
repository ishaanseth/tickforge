"""Round 101: business-group spillovers."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r101  # noqa: E402


def test_the_bar() -> None:
    assert r101.N_TESTS101 == 188
    assert abs(r101.ALPHA101 - 0.05 / 188) < 1e-12


def test_dated_joins() -> None:
    spec = {"groups": {"Adani": ["ADANIENT"], "Holcim": ["X"]}, "joins": {"ACC": [["Adani", 20220916]]}}
    assert "ACC" not in r101.members(spec, 20220915)
    assert r101.members(spec, 20220916)["ACC"] == "Adani"
