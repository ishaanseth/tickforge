"""Round 263: strikes are out of the money and legs enter at 14:00."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r263


def test_strikes() -> None:
    assert r263.legs_for("strangle", 24000, 24010) == [(24150, "CE"), (23850, "PE")]
    assert r263.legs_for("trend", 24000, 24010) == [(24050, "CE")]
    assert r263.legs_for("trend", 24000, 23990) == [(23950, "PE")]


def test_target_and_close_exit() -> None:
    b = pd.DataFrame([(1400, 10, 11, 10), (1430, 20, 31, 25), (1515, 5, 5, 5)], columns=["t", "open", "high", "close"])
    assert r263.leg_trade(b, 3.0) == (10.0, 30.0)
    assert r263.leg_trade(b, None) == (10.0, 5.0)
