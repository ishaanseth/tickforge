"""Crypto round C1: signals use only past closes, positions lag two days, costs and tax are booked as planned."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c1  # noqa: E402


def test_signals_use_only_past() -> None:
    c = np.linspace(100, 300, 400)
    for idea in c1.IDEAS:
        a = c1.signal(c, idea)
        b = c1.signal(np.concatenate([c[:300], c[300:] * 0.1]), idea)
        assert np.array_equal(np.nan_to_num(a[:300]), np.nan_to_num(b[:300]))


def test_position_lags_two_days() -> None:
    sig = np.array([np.nan, 1, 0, 1, 1])
    assert list(c1.position(sig)) == [0, 0, 0, 1, 0]


def test_costs_charged_on_changes() -> None:
    c = np.full(6, 100.0)
    pos = np.array([0, 0, 1, 1, 0, 0.0])
    r = c1.daily(c, pos)
    assert np.isclose(r.sum(), -2 * c1.SIDE)


def test_tax_on_gain_and_tds() -> None:
    dates = np.array([20200101, 20200102, 20200103, 20200104])
    c = np.array([100.0, 100.0, 200.0, 200.0])
    pos = np.array([0, 0, 1, 0.0])  # bought at close 2, sold at close 3
    lost = c1.after_tax(dates, c, pos, 20200101, 20200104, recover_tds=False)
    back = c1.after_tax(dates, c, pos, 20200101, 20200104, recover_tds=True)
    units = (1 - c1.SIDE) / 100
    sale = units * 200
    net = sale * (1 - c1.SIDE)
    end = net - c1.TAX * (net - 1) - c1.TDS * sale
    assert np.isclose(lost[0], end - 1)
    assert np.isclose(back[0], end + c1.TDS * sale - 1)
