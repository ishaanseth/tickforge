"""Crypto round C3: weights look only backwards and the tax account books partial sales."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "crypto"))
import c1
import c3


def test_partial_sale_is_taxed_on_its_share_of_the_gain() -> None:
    d = np.array([20200101, 20200102, 20200103, 20200104, 20200105])
    c = np.array([[100.0], [100.0], [200.0], [200.0], [200.0]])
    w = np.array([[0.0], [0.0], [1.0], [0.5], [0.5]])  # buy at close 2, sell half at close 3
    got = c3.after_tax(d, c, w, 20200101, 20200103, recover_tds=False)
    units = (1 - c1.SIDE) / 100
    value = units * 200
    sale = value / 2
    net = sale * (1 - c1.SIDE)
    gain = net - 0.5
    cash = net - c1.TAX * gain - c1.TDS * sale
    end = cash + units / 2 * 200 * (1 - c1.SIDE)
    assert np.isclose(got[0], end - 1)


def test_costs_follow_weight_changes() -> None:
    c = np.full((5, 2), 50.0)
    w = np.array([[0, 0], [0, 0], [1, 0], [0, 1], [0, 1.0]])
    assert np.isclose(c3.daily(c, w).sum(), -3 * c1.SIDE)
