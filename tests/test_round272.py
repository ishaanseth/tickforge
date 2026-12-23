"""Round 272: pooled smart-beta and secondary index changes."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r272  # noqa: E402

NOTICE = """
                                                    Date: September 13, 2020
These changes shall become effective from September 29, 2020 (close of September 28, 2020).

1)       NIFTY Alpha 50 Index

The following companies are being excluded:

     Sr. No.                      Company Name                           Symbol
        1      Bank of India                                         BANKINDIA
        2      Biocon Ltd.                                           BIOCON

The following companies are being included:

     Sr. No.                       Company Name                         Symbol
        1      Ceat Ltd.                                             CEATLTD
        2      Raymond Ltd.                                          RAYMOND

2)       Nifty Next 50

The following companies are being included:

     Sr. No.                       Company Name                         Symbol
        1      Raymond Ltd.                                          RAYMOND

3)       Nifty Midcap 150

The following companies are being included:

     Sr. No.                       Company Name                         Symbol
        1      Biocon Ltd.                                           BIOCON

4)       Nifty Smallcap 250

The following companies are being excluded:

     Sr. No.                       Company Name                         Symbol
        1      Biocon Ltd.                                           BIOCON
        2      Bank of India                                         BANKINDIA
"""


def test_the_bar() -> None:
    assert r272.N_TESTS272 == 378
    assert abs(r272.ALPHA272 - 0.05 / 378) < 1e-12


def test_headings() -> None:
    assert r272.heading_key("NIFTY Alpha 50 Index") == "niftyalpha50"
    assert r272.heading_key("NIFTY100 Low Volatility 30 Index: No Change") == "nifty100lowvolatility30"
    assert r272.heading_key("Nifty Midcap150 Momentum 50") in r272.POOLED


def test_parse_tiers_and_netting() -> None:
    p = r272.parse([(20200914, "a.pdf", NOTICE)])
    rows = {(r["index"], r["symbol"], r["action"]) for r in p["rows"]}
    assert ("Nifty Alpha 50", "CEATLTD", "add") in rows
    assert all(r["symbol"] != "RAYMOND" for r in p["rows"])  # joins the Next 50: a tier move
    assert all(r["effective"] == 20200929 for r in p["rows"])
    ev = {e["symbol"]: e["action"] for e in p["events"]}
    assert ev["CEATLTD"] == "add"
    assert ev["BANKINDIA"] == "delete"  # dropped from two pooled indices
    assert ev["BIOCON"] == "delete"  # -1 (Alpha) +1 (Midcap) -1 (Smallcap) = -1
    assert {d["why"] for d in p["drops"]} == {"tier move"}


def test_biocon_nets_to_delete_without_alpha() -> None:
    text = NOTICE.replace("        2      Biocon Ltd.                                           BIOCON\n\nThe", "\nThe")
    p = r272.parse([(20200914, "a.pdf", text)])
    assert "BIOCON" not in {e["symbol"] for e in p["events"]}  # +1 Midcap -1 Smallcap
    assert any(d["why"] == "netted out" and d["symbol"] == "BIOCON" for d in p["drops"])


def test_repeat_is_one_event() -> None:
    later = NOTICE.replace("September 29, 2020", "October 5, 2020")
    p = r272.parse([(20200914, "a.pdf", NOTICE), (20200920, "b.pdf", later)])
    ceat = [r for r in p["rows"] if r["symbol"] == "CEATLTD"]
    assert len(ceat) == 1
    assert ceat[0]["announced"] == 20200914
    assert ceat[0]["effective"] == 20201005


def test_deferred_exit() -> None:
    assert r272.exit_day({"announced": 20200218, "effective": 20200327}) == (0, 20200323)
    assert r272.exit_day({"announced": 20200323, "effective": 20200327}) == (0, 20200325)
    assert r272.exit_day({"announced": 20200610, "effective": 20200626}) == (20200626, 0)


def make_data() -> dict[str, Any]:
    dates = np.array([20200101 + i for i in range(100)])
    close = np.ones((100, 2))
    return {"dates": dates, "syms": np.array(["AAA", "BBB"]), "close": close,
            "traded": np.array([[True, False]] * 100)}  # fmt: skip


def test_place_and_book() -> None:
    d = make_data()
    day = d["dates"]
    evs = [{"symbol": "AAA", "announced": int(day[90]), "effective": int(day[95]), "action": "delete"},
           {"symbol": "BBB", "announced": int(day[90]), "effective": int(day[95]), "action": "add"},
           {"symbol": "BBB", "announced": int(day[91]), "effective": int(day[95]), "action": "delete"}]  # fmt: skip
    pl = r272.place(evs, d["dates"], d["syms"], d["close"], d["traded"])
    assert pl[0]["why"] == ""
    assert pl[0]["future"]
    assert (pl[0]["entry"], pl[0]["exit"]) == (91, 94)
    assert pl[1]["why"] == ""
    assert not pl[1]["future"]
    assert pl[2]["why"] == "deletion without a future"
    T = 100
    data = {"dates": d["dates"], "sret": np.full((T, 2), 0.01), "fret": np.full((T, 2), 0.02), "nifty": np.zeros(T)}
    _, r, counts = r272.book(data, pl, gross=True)
    assert (counts["legs"], counts["futures"]) == (2, 1)
    assert np.allclose(r[92:95], (-0.02 + 0.01) / 2)
    assert r[91] == 0.0
    assert r[95] == 0.0
    _, rc, _ = r272.book(data, pl)
    assert rc[91] < 0
    assert rc[94] < r[94]


def test_costs() -> None:
    assert abs(r272.leg_cost(True, 1.0) - r272.leg_cost(False, 1.0)) > 0
    assert r272.leg_cost(True, 1.5) > r272.leg_cost(True, 1.0)
