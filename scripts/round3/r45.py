"""Round 45: shares added to the Nifty Next 50 (docs/round45_plan.md), idea 109.

Buy each share added to the Nifty Next 50 (the CNX Nifty Junior until 2015) at the close of the first trading day
after the announcement and sell it at the close of an exit day before it joins, against a short Nifty position of
the same value. A share that the same notice drops from the Nifty 50 is left out, since Nifty 50 funds sell it.
Everything else (the notices, the reader, the placing, the book and the costs) is round 35's.

Usage: python r45.py check | fit | gross | test
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterable
from dataclasses import replace
from typing import Any

import r35
from r3common import ROOT, qualifies, save
from r5common import LAST_DAY5

OUT45 = ROOT / "results" / "round45"
N_TESTS45 = 109  # 108 tests in rounds 1 to 44, 1 idea here
ALPHA45 = 0.05 / N_TESTS45
MIN_EVENTS45 = 20
NEXT50 = re.compile(r"(?i)^(?:s&p\s+)?(?:cnx\s+)?nifty\s+(?:junior|next\s*50)(?:\s+index)?\s*:?$")
LEAVER = "left the Nifty 50"


def additions45(docs: Iterable[tuple[int, str, str]]) -> tuple[list[r35.Addition], list[r35.Addition]]:
    """(additions, Nifty 50 leavers) from (date, file name, text) notices, oldest first. A share announced again
    before it joins is one addition with the first announcement date and the latest notice's effective date."""
    out: list[r35.Addition] = []
    leavers: list[r35.Addition] = []
    for d, name, text in sorted(docs):
        eff = r35.effective(text)
        if eff is None:
            continue
        parts = r35.sections(text)
        out50 = {r35.norm(c) for h, lines in parts if r35.NIFTY50.match(h) for c, _ in r35.table(lines, r35.EXCLUDED)}
        for head, lines in parts:
            if not NEXT50.match(head):
                continue
            for company, sym in r35.table(lines, r35.INCLUDED):
                if r35.norm(company) in out50:
                    leavers.append(r35.Addition(d, eff, company, sym, name))
                    continue
                same = [a for a in out if r35.norm(a.name) == r35.norm(company) and d <= a.effective]
                if same:
                    same[-1].effective = eff
                    same[-1].symbol = same[-1].symbol or sym
                else:
                    out.append(r35.Addition(d, eff, company, sym, name))
    return out, leavers


def load45() -> tuple[list[r35.Addition], list[r35.Addition]]:
    docs = [(d, n, r35.pdf_text(n)) for d, n, _ in r35.notices()]
    adds, leavers = additions45(docs)
    return r35.with_symbols(adds, r35.name_symbols(t for _, _, t in docs)), leavers


def check45(panel: Any, events: list[r35.Event], leavers: list[r35.Addition]) -> dict[str, Any]:
    import r8

    def window(lo: int, hi: int) -> dict[str, Any]:
        inside = [e for e in events if lo <= e.add.announced <= hi]
        placed = [e for e in inside if not e.why]
        missing = 1.0 - len(placed) / len(inside) if inside else 1.0
        left = sum(lo <= a.announced <= hi for a in leavers)
        return {"additions": len(inside), "placed": len(placed), "missing_share": missing, "nifty50_leavers": left}

    fit = window(r8.FIT8[0], r8.FIT8[1])
    test = window(r8.TEST_START8, LAST_DAY5)
    by_year: dict[int, list[int]] = {}
    for e in events:
        y = e.add.announced // 10000
        by_year.setdefault(y, [0, 0])
        by_year[y][0] += 1
        by_year[y][1] += int(not e.why)
    ok = all(w["placed"] >= MIN_EVENTS45 and w["missing_share"] <= r35.MAX_MISSING for w in (fit, test))
    days = panel.dates
    listed = [
        {
            "announced": e.add.announced,
            "effective": e.add.effective,
            "name": e.add.name,
            "symbol": e.add.symbol,
            "notice": e.add.notice,
            "entry": int(days[e.entry]) if e.entry >= 0 else None,
            "exit_rebalance": int(days[e.exits["rebalance"]]) if e.exits["rebalance"] >= 0 else None,
            "dropped": e.why,
        }
        for e in events
    ] + [
        {
            "announced": a.announced,
            "effective": a.effective,
            "name": a.name,
            "symbol": a.symbol,
            "notice": a.notice,
            "entry": None,
            "exit_rebalance": None,
            "dropped": LEAVER,
        }
        for a in leavers
    ]
    return {
        "fit": fit,
        "test": test,
        "by_year": {str(y): {"additions": v[0], "placed": v[1]} for y, v in sorted(by_year.items())},
        "passes": ok,
        "additions": sorted(listed, key=lambda x: (x["announced"], x["name"])),
    }


def fit45(panel: Any, events: list[r35.Event]) -> dict[str, Any]:
    import r8

    rows = []
    for x in r35.EXITS:
        st, b = r35.summary(panel, r35.book35(panel, events, x), *r8.FIT8)
        st.pop("monthly")
        rows.append({"exit": x, **st, "beta": b, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "next50_additions", "fit": list(r8.FIT8), "grid": rows, "qualifying": len(good), "frozen": frozen}


def passes45(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA45)


def test45(panel: Any, events: list[r35.Event], rule: dict[str, Any]) -> dict[str, Any]:
    out = r35.test35(panel, events, rule)
    out["idea"] = "next50_additions"
    out["bar"] = ALPHA45
    main = {k: out[k] for k in ("mean_month", "years_up", "years", "p_one_sided")}
    out["passes"] = passes45(main)
    return out


def main(stage: str) -> None:
    OUT45.mkdir(parents=True, exist_ok=True)
    import r8

    adds, leavers = load45()
    panel = r8.load()
    need: dict[int, set[str]] = {}
    for a in adds:
        k = r35.file_day_before(panel.dates, panel.have, a.announced, strict=False)
        if k >= 0 and a.symbol:
            need.setdefault(int(panel.dates[k]), set()).add(a.symbol)
    events = r35.place(panel, adds, r35.columns(panel, need, r35.DATA35 / "cols45.pkl"))
    if stage == "check":
        out = check45(panel, events, leavers)
        save(OUT45 / "data_check.json", out)
        save(OUT45 / "source_md5.json", r35.md5s35())
        print(json.dumps({k: v for k, v in out.items() if k != "additions"}, indent=1))
        for e in out["additions"]:
            print(e["announced"], e["effective"], e["symbol"], e["name"][:40], e["entry"], e["exit_rebalance"],
                  e["dropped"])  # fmt: skip
        return
    if not json.loads((OUT45 / "data_check.json").read_text())["passes"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        out = fit45(panel, events)
        save(OUT45 / "next50_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {"exit": fz["exit"], "params": ["exit"], "beta": fz["beta"],
                                          "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT45 / "frozen.json", {"next50_additions": frozen})
        for r in out["grid"]:
            print(r["exit"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 3), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # fit years with no costs, a description only
        out = fit45(replace(panel, cost_scale=0.0), events)
        rows = [{"exit": r["exit"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                for r in out["grid"]]  # fmt: skip
        save(OUT45 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT45 / "frozen.json").read_text())["next50_additions"]
        if rule is None:
            print("nothing frozen")
            return
        out = test45(panel, events, rule)
        save(OUT45 / "next50_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
