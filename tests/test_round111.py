"""Round 111: news with regulators and investigators."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r111  # noqa: E402


def test_the_bar() -> None:
    assert r111.N_TESTS111 == 198
    assert abs(r111.ALPHA111 - 0.05 / 198) < 1e-12


def test_score_is_minus_the_share_of_such_news() -> None:
    rows = r111.load_news(["ABC\t20200105:6:3,20200120:4:0,20200131:9:9"])["ABC"]
    assert math.isclose(r111.enforce_score(rows, 20200131), -3 / 10 + 1e-4 * math.log(10))
    assert math.isnan(r111.enforce_score(rows, 20200105))  # the day itself is not counted
    assert math.isclose(r111.enforce_score(rows, 20200110), -3 / 6 + 1e-4 * math.log(6))
