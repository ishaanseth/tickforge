"""Round 37: shares dropped from the Nifty 50 (docs/round37_plan.md), idea 101.

Buy each share dropped from the Nifty 50 at the close of the last trading day before the change takes effect (the
close where index funds sell it) and sell it H trading days later, against a short Nifty position of the same
value. Round 35's notices, symbols and book; round 8's share prices and costs.

Usage: python r37.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
from r3common import ROOT, qualifies, save
from r5common import LAST_DAY5
from r35 import (
    DATA35,
    EXCLUDED,
    NIFTY50,
    Addition,
    Event,
    book35,
    columns,
    effective,
    file_day_before,
    md5s35,
    name_symbols,
    norm,
    notices,
    pdf_text,
    sections,
    summary,
    table,
    with_symbols,
)

OUT37 = ROOT / "results" / "round37"
N_TESTS37 = 101  # 100 tests in rounds 1 to 36 and the fund test, 1 idea here
ALPHA37 = 0.05 / N_TESTS37
HOLDS = (10, 20)
PRIOR_DAYS = 80
MIN_PRIOR = 60
MIN_EVENTS = 10
MAX_MISSING = 0.10
STOPPED = "stopped trading"


def deletions(docs: list[tuple[int, str, str]]) -> list[Addition]:
    """Nifty 50 deletions from (date, file name, text) notices, oldest first. A share announced again before it
    leaves is one deletion with the first announcement date and the latest notice's effective date."""
    out: list[Addition] = []
    for d, name, text in sorted(docs):
        eff = effective(text)
        for head, lines in sections(text):
            if not NIFTY50.match(head) or eff is None:
                continue
            for company, sym in table(lines, EXCLUDED):
                same = [a for a in out if norm(a.name) == norm(company) and d <= a.effective]
                if same:
                    same[-1].effective = eff
                    same[-1].symbol = same[-1].symbol or sym
                else:
                    out.append(Addition(d, eff, company, sym, name))
    return out


def load_deletions() -> list[Addition]:
    docs = [(d, n, pdf_text(n)) for d, n, _ in notices()]
    return with_symbols(deletions(docs), name_symbols(t for _, _, t in docs))


def place37(panel: Any, dels: list[Addition], cols: dict[tuple[int, str], int]) -> list[Event]:
    dates, have, close = panel.dates, panel.have, panel.close
    days = np.flatnonzero(have)
    out = []
    for a in dels:
        ref = file_day_before(dates, have, a.announced, strict=False)
        entry = file_day_before(dates, have, a.effective, strict=True)
        k = int(np.searchsorted(days, entry)) if entry >= 0 else -1
        exits = {f"h{h}": int(days[k + h]) if k >= 0 and k + h < len(days) else -1 for h in HOLDS}
        j = cols.get((int(dates[ref]), a.symbol or ""), -1) if ref >= 0 else -1
        why = ""
        if a.effective > LAST_DAY5 or entry < 0 or min(exits.values()) < 0:
            why = "after the data"
        elif not a.symbol:
            why = "no symbol"
        elif j < 0:
            why = "not in the share files"
        elif ref < PRIOR_DAYS or int(np.isfinite(close[ref - PRIOR_DAYS + 1 : ref + 1, j]).sum()) < MIN_PRIOR:
            why = "too little trading before"
        elif entry < ref:
            why = "entry before the announcement"
        elif not np.isfinite(close[entry:, j][have[entry:]][max(HOLDS) :]).any():
            why = STOPPED
        elif not all(np.isfinite(close[i, j]) for i in (entry, *exits.values())):
            why = "no close on a trading day"
        out.append(Event(a, j, entry, exits, why))
    return out


def fit37(panel: Any, events: list[Event]) -> dict[str, Any]:
    import r8

    rows = []
    for h in HOLDS:
        st, b = summary(panel, book35(panel, events, f"h{h}"), *r8.FIT8)
        st.pop("monthly")
        rows.append({"hold": h, **st, "beta": b, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "index_deletions", "fit": list(r8.FIT8), "grid": rows, "qualifying": len(good), "frozen": frozen}


def passes37(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA37)


def test37(panel: Any, events: list[Event], rule: dict[str, Any]) -> dict[str, Any]:
    import r8

    hi = int(panel.dates[-1])
    x = f"h{rule['hold']}"

    def run(p: Any, lo: int, top: int) -> dict[str, Any]:
        return summary(p, book35(p, events, x), lo, top, rule["beta"])[0]

    main = run(panel, r8.TEST_START8, hi)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(panel, cost_scale=2.0), r8.TEST_START8, hi),
        "2017_2021": run(panel, r8.TEST_START8, 20211231),
        "2022_on": run(panel, 20220101, hi),
    }
    return {
        "idea": "index_deletions",
        "rule": {"hold": rule["hold"]},
        "beta": rule["beta"],
        "test": [r8.TEST_START8, hi],
        **main,
        "bar": ALPHA37,
        "passes": passes37(main),
        "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()},
    }


def check37(panel: Any, events: list[Event]) -> dict[str, Any]:
    import r8

    def window(lo: int, hi: int) -> dict[str, Any]:
        inside = [e for e in events if lo <= e.add.announced <= hi]
        placed = [e for e in inside if not e.why]
        stopped = [e for e in inside if e.why == STOPPED]
        counted = len(inside) - len(stopped)
        missing = 1.0 - len(placed) / counted if counted else 1.0
        return {"deletions": len(inside), "placed": len(placed), "stopped_trading": len(stopped),
                "missing_share": missing}  # fmt: skip

    fit = window(r8.FIT8[0], r8.FIT8[1])
    test = window(r8.TEST_START8, LAST_DAY5)
    by_year: dict[int, list[int]] = {}
    for e in events:
        y = e.add.announced // 10000
        by_year.setdefault(y, [0, 0])
        by_year[y][0] += 1
        by_year[y][1] += int(not e.why)
    ok = all(w["placed"] >= MIN_EVENTS and w["missing_share"] <= MAX_MISSING for w in (fit, test))
    days = panel.dates
    listed = [
        {
            "announced": e.add.announced,
            "effective": e.add.effective,
            "name": e.add.name,
            "symbol": e.add.symbol,
            "notice": e.add.notice,
            "entry": int(days[e.entry]) if e.entry >= 0 else None,
            "dropped": e.why,
        }
        for e in events
    ]
    return {
        "fit": fit,
        "test": test,
        "by_year": {str(y): {"deletions": v[0], "placed": v[1]} for y, v in sorted(by_year.items())},
        "passes": ok,
        "deletions": listed,
    }


def main(stage: str) -> None:
    OUT37.mkdir(parents=True, exist_ok=True)
    import r8

    dels = load_deletions()
    panel = r8.load()
    need: dict[int, set[str]] = {}
    for a in dels:
        k = file_day_before(panel.dates, panel.have, a.announced, strict=False)
        if k >= 0 and a.symbol:
            need.setdefault(int(panel.dates[k]), set()).add(a.symbol)
    events = place37(panel, dels, columns(panel, need, DATA35 / "cols37.pkl"))
    if stage == "check":
        out = check37(panel, events)
        save(OUT37 / "data_check.json", out)
        save(OUT37 / "source_md5.json", md5s35())
        print(json.dumps({k: v for k, v in out.items() if k != "deletions"}, indent=1))
        for e in out["deletions"]:
            print(e["announced"], e["effective"], e["symbol"], e["name"][:40], e["entry"], e["dropped"])
        return
    if not json.loads((OUT37 / "data_check.json").read_text())["passes"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        out = fit37(panel, events)
        save(OUT37 / "index_deletions_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {"hold": fz["hold"], "params": ["hold"], "beta": fz["beta"],
                                          "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT37 / "frozen.json", {"index_deletions": frozen})
        for r in out["grid"]:
            print(r["hold"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 3), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # fit years with no costs, a description only
        out = fit37(replace(panel, cost_scale=0.0), events)
        rows = [{"hold": r["hold"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                for r in out["grid"]]  # fmt: skip
        save(OUT37 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT37 / "frozen.json").read_text())["index_deletions"]
        if rule is None:
            print("nothing frozen")
            return
        out = test37(panel, events, rule)
        save(OUT37 / "index_deletions_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
