"""Round 125: the dearest futures' carry, holding the shares and rolling the futures."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r125  # noqa: E402


def test_the_bar() -> None:
    assert r125.N_TESTS125 == 215
    assert abs(r125.ALPHA125 - 0.05 / 215) < 1e-12


def test_choose_keeps_names_inside_the_buffer() -> None:
    lg = {s: (float(g), 0.0) for s, g in zip("ABCDEFGH", (8, 7, 6, 5, 4, 3, 2, 1), strict=True)}
    assert r125.choose(lg, [], 2, 1) == ["A", "B"]
    assert r125.choose(lg, ["D"], 2, 2) == ["A", "D"]  # D is 4th, inside the top 4, so it stays
    assert r125.choose(lg, ["E"], 2, 2) == ["A", "B"]  # E is 5th, outside, so it goes
    assert r125.choose(lg, ["D"], 2, 1) == ["A", "B"]  # without the buffer only the top 2 are held
