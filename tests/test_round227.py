"""Round 227: following foreign investors into sectors."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r227  # noqa: E402


def row(sr: str, name: str, groups: list[list[str]]) -> str:
    cells = [sr, name] + [c for g in groups for c in g]
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def page(head: list[str], body: list[str]) -> str:
    top = "<tr><td></td><td></td>" + "".join(f"<td>{h}</td>" for h in head) + "</tr>"
    subs = ["Sr. No.", "Sectors"] + ["Equity", "Debt", "Total"] * 2 * len(head)
    return "<table>" + top + "<tr>" + "".join(f"<td>{c}</td>" for c in subs) + "</tr>" + "".join(body) + "</table>"


def g(eq: str) -> list[str]:
    return [eq, "0", eq, "1", "0", "1"]  # rupees (equity, debt, total), then dollars


def test_the_bar() -> None:
    assert r227.N_TESTS227 == 317
    assert abs(r227.ALPHA227 - 0.05 / 317) < 1e-12


def test_page_names_become_dates() -> None:
    assert r227.report_day("FIIInvestSector_June302026.html") == 20260630
    assert r227.report_day("FIIInvestSector_Feb292012.html") == 20120229
    assert r227.usable_from(20201216) == 20201231


def test_utf16_pages_are_read() -> None:
    assert r227.decode("<tr><td>Banks</td></tr>".encode("utf-16")) == "<tr><td>Banks</td></tr>"


def test_parse_two_fortnight_report() -> None:
    head = ["AUC as on Dec 31", "Net Investment Dec 16-31", "Net Investment Jan 01-15", "AUC as on Jan 15"]
    body = [row("1", "Banks", [g("1,000"), g("100"), g("-50"), g("1,060")]),
            row("2", "Utilities3", [g("400"), g("10"), g("5"), g("420")]),
            row("3", "Oil & Gas", [g("600"), g("-10"), g("20"), g("610")]),
            row("4", "Coal", [g("9"), g("9"), g("9"), g("9")])]  # fmt: skip
    rep = r227.parse_report(page(head, body))
    assert rep["bank"] == (1100.0, -50.0)  # the AUC at the last fortnight's start, its net investment
    assert rep["energy"] == (1000.0, 25.0)  # oil and gas plus utilities
    assert "coal" not in rep
