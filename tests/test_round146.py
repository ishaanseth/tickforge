"""Round 146: peer momentum from return-based industries."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r146  # noqa: E402


def test_the_bar() -> None:
    assert r146.N_TESTS146 == 236
    assert abs(r146.ALPHA146 - 0.05 / 236) < 1e-12


def test_peers_score_leaves_the_stock_out() -> None:
    rng = np.random.default_rng(0)
    days = r146.CORR_DAYS
    f = rng.normal(0, 0.02, (2, days))
    x = np.vstack([f[k % 2] + rng.normal(0, 0.002, days) for k in range(60)])  # two tight groups
    syms = [f"S{k}" for k in range(60)]
    sc = r146.peer_scores(x, syms)
    mom = np.prod(1 + x[:, -r146.MOM_DAYS :], axis=1) - 1
    same = [j for j in range(60) if j % 2 == 0 and j != 0]
    assert abs(sc["S0"] - float(np.mean(mom[same]))) < 0.01  # peers in its group share the factor
    assert abs(sc["S0"] - float(np.mean(mom[1::2]))) > 0.01  # not the other group
