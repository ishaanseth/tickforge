"""Round 79: timing the Nifty from who holds index futures."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r79  # noqa: E402

FILE = (
    '"Participant wise Open Interest (no. of contracts) in Equity Derivatives as on January 04, 2012",,,,\n'
    "CLIENT_TYPE,Future Index Long,Future Index Short,Future Stock Long,Future Stock Short\n"
    "Client,241026,245456,581860,225699\n"
    "FII,232078,216193,330011,651220\n"
    "TOTAL,1,1,1,1\n"
)


def test_parse_reads_index_futures_by_participant() -> None:
    p = r79.parse79(FILE)
    assert p["CLIENT"] == (241026.0, 245456.0)
    assert p["FII"] == (232078.0, 216193.0)
    assert r79.parse79("<html>") == {}
    assert r79.N_TESTS79 == 158


def test_file_names_use_day_month_year() -> None:
    assert r79._ddmmyyyy(20120104) == "04012012"


def test_clients_are_read_the_other_way() -> None:
    x = np.array([0.5] * 20 + [0.6, 0.4])
    sh = {"FII": x, "CLIENT": x}
    s_fii, _ = r79.signal("fii_level", {"lookback": 20, "hold": 1}, sh)
    s_cl, _ = r79.signal("client_contra", {"lookback": 20, "hold": 1}, sh)
    assert s_fii[20] == 1.0
    assert s_cl[20] == -1.0


def test_change_compares_with_k_days_earlier() -> None:
    s, hold = r79.signal("fii_change", {"k": 2}, {"FII": np.array([0.5, 0.4, 0.6, 0.3]), "CLIENT": np.zeros(4)})
    assert hold == 2
    assert np.isnan(s[:2]).all()
    assert s[2:].tolist() == [1.0, -1.0]
