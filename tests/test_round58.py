"""Round 58: index futures away from max pain on the day before expiry."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r57  # noqa: E402
import r58  # noqa: E402
from r5common import side_costs  # noqa: E402


def test_away_flips_the_gross_move_and_still_charges_costs() -> None:
    t = r57.Trade("NIFTY", 20210128, 20210127, pain=14100.0, level=14000.0, ret=0.01)
    buy, sell = side_costs("nifty", 1.0)
    toward = r57.trade_return(t, 0.0)
    against = r57.trade_return(r58.away([t])[0], 0.0)
    assert toward == pytest.approx(0.01 - (buy + sell))
    assert against == pytest.approx(-0.01 - (buy + sell))


def test_away_keeps_unpriced_trades_unpriced() -> None:
    t = r57.Trade("BANKNIFTY", 20210128, 20210127, pain=float("nan"), level=30000.0, ret=float("nan"))
    f = r58.away([t])[0]
    assert np.isnan(f.ret)
    assert r57.trade_return(f, 0.0) is None


def test_frozen_setting_and_bar() -> None:
    assert r58.DAYS58 == 1
    assert r58.THRESHOLD58 == 0.0
    assert r58.N_TESTS58 == 122
    assert abs(r58.ALPHA58 - 0.05 / 122) < 1e-12
