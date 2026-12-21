"""Round 183: following foreign investors' daily flows into Indian shares."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r183  # noqa: E402

SAMPLE = """<td>02-Jan-2019</td><td>Equity</td><td>Stock Exchange</td><td>2193.74</td><td>1,721.67</td>
<td>472.07</td><td>67.72</td> <td>03-Jan-2019</td><td>Equity</td><td>Stock Exchange</td><td>2785.19</td>
<td>3186.34</td><td>(1,401.15)</td><td>(57.63)</td>"""


def test_the_bar() -> None:
    assert r183.N_TESTS183 == 273
    assert abs(r183.ALPHA183 - 0.05 / 273) < 1e-12


def test_parse_month() -> None:
    rows = r183.parse_month(SAMPLE)
    assert rows == {20190102: 472.07, 20190103: -1401.15}
    assert r183.amount("(12.50)") == -12.5
