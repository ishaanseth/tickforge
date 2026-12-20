"""Round 144: the tone of quarterly-results news."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r144  # noqa: E402


def test_the_bar() -> None:
    assert r144.N_TESTS144 == 234
    assert abs(r144.ALPHA144 - 0.05 / 234) < 1e-12


def test_mean_tone_is_article_weighted_over_the_window() -> None:
    tone = r144.load_tone(["INFY\t20200110:2:1.00,20200120:1:-2.00,20200131:5:9.0", ""])
    rows = tone["INFY"]
    assert math.isclose(r144.mean_tone(rows, 20200131), 0.0)  # (2*1 - 2) / 3; the signal day itself is left out
    assert math.isnan(r144.mean_tone(rows[:1], 20200131))  # 2 articles are too few
