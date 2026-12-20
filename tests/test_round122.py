"""Round 122: timing the Nifty from who holds index options."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r122  # noqa: E402

FILE = (
    '"Participant wise Open Interest (no. of contracts) in Equity Derivatives as on Jan 03, 2017",,,\n'
    "Client Type,Future Index Long,Future Index Short,Option Index Call Long,Option Index Put Long,"
    "Option Index Call Short,Option Index Put Short\n"
    "Client,1,2,40,30,20,10\n"
    "FII,5,5,0,0,0,0\n"
)


def test_the_bar() -> None:
    assert r122.N_TESTS122 == 212
    assert abs(r122.ALPHA122 - 0.05 / 212) < 1e-12


def test_parse_and_bullish_share() -> None:
    p = r122.parse122(FILE)
    assert p["CLIENT"] == (40.0, 30.0, 20.0, 10.0)
    assert math.isclose(r122.bullish(p["CLIENT"]), (40 + 10) / 100)  # calls long and puts short
    assert math.isnan(r122.bullish(p["FII"]))


def test_clients_are_read_the_other_way() -> None:
    import numpy as np

    x = np.array([0.5] * 25 + [0.9])
    sh = {"FII": x, "CLIENT": x}
    s_fii, _ = r122.signal("fii_options", {"lookback": 20, "hold": 1}, sh)
    s_cli, _ = r122.signal("client_contra", {"lookback": 20, "hold": 1}, sh)
    assert s_fii[-1] == 1.0
    assert s_cli[-1] == -1.0
