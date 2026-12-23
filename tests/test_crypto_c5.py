"""Crypto round C5: cash for seven days starting two days after a spike."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c1
import c5


@pytest.mark.skipif(not (c1.DATA / "BTC-USD.json").exists(), reason="needs make crypto's Bitcoin prices")
def test_spike_moves_to_cash_from_two_days_later_for_seven_days() -> None:
    d, _, w = c5.attention_weights([20200110])
    i = int(np.where(d == 20200110)[0][0])
    assert w[i, 0] == 1
    assert w[i + 1, 0] == 1
    assert (w[i + 2 : i + 9, 0] == 0).all()
    assert w[i + 9, 0] == 1
