"""Round 36: shares entering the F&O ban."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r8  # noqa: E402
import r36  # noqa: E402


def test_reading_ban_files() -> None:
    assert r36.parse_ban("Securities in Ban For Trade Date 15-JAN-2020: NIL\n") == (20200115, [])
    assert r36.parse_ban("Securities in Ban For Trade Date 01-July-2009,\n1,BAJAJHIND\n") == (20090701, ["BAJAJHIND"])
    text = "Securities in Ban For Trade Date 15-Dec-2026:\n1,AMBUJACEM\n2,M&M\n"
    assert r36.parse_ban(text) == (20261215, ["AMBUJACEM", "M&M"])
    assert r36.parse_ban("<!DOCTYPE html>") == (None, [])


def test_entries_are_new_names_against_the_last_list_read() -> None:
    bans = {20200102: ["A"], 20200103: ["A", "B"], 20200106: [], 20200108: ["B", "C"]}
    assert r36.entries(bans) == [(20200103, "B"), (20200108, "B"), (20200108, "C")]


def toy(rets: np.ndarray) -> r8.Panel:
    n, m = rets.shape
    d = np.datetime64("2010-01-01") + np.arange(n * 2)
    d = d[np.is_busday(d)][:n]
    dates = np.array([int(str(x).replace("-", "")) for x in d])
    close = 100.0 * np.cumprod(1.0 + rets, axis=0)
    z = np.zeros(n)
    return r8.Panel(dates, [f"INE{j:03d}" for j in range(m)], close, rets.astype(np.float32),
                    np.ones((n, m), np.float32), np.ones((n, m), bool), np.full((n, m), 0.5, np.float32),
                    np.ones(n, bool), z, z, np.zeros(0, np.int64))  # fmt: skip


def test_placing_and_the_fall_filter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r36, "PRIOR_DAYS", 5)
    monkeypatch.setattr(r36, "MIN_PRIOR", 4)
    rets = np.zeros((40, 2))
    rets[6:11, 0] = -0.01  # share 0 falls over the 5 days to close 10
    rets[6:11, 1] = 0.01
    p = toy(rets)
    d = p.dates
    ents = [(int(d[11]), "AAA"), (int(d[11]), "BBB"), (int(d[3]), "AAA"), (int(d[35]), "AAA"), (int(d[11]), "ZZZ")]
    cols = {(int(d[10]), "AAA"): 0, (int(d[10]), "BBB"): 1, (int(d[2]), "AAA"): 0, (int(d[34]), "AAA"): 0}
    ev = r36.place36(p, ents, cols)
    assert [e.why for e in ev] == [
        "",
        "",
        "too little trading before",
        "no share file on the entry or exit day",
        "not in the share files",
    ]
    assert (ev[0].entry, ev[0].exits) == (11, {"h5": 16, "h10": 21})
    assert r36.fell(p, ev[0])
    assert not r36.fell(p, ev[1])
    assert [e.add.symbol for e in r36.chosen(p, ev, "fell")] == ["AAA"]


def test_bar() -> None:
    assert r36.N_TESTS36 == 100
    assert pytest.approx(0.0005) == r36.ALPHA36
