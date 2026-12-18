"""Round 40: after a split or bonus issue (docs/round40_plan.md), idea 104.

Buy a share at the close of its split or bonus ex-date, if it was among round 8's 200 most traded at the month end
before, and sell it H trading days later, against a short Nifty position of the same value. Events are round 8's
from Yahoo Finance; prices and costs are round 8's; the book is round 35's, with round 8's delisting loss.

Usage: python r40.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import r8
from r3common import ROOT, qualifies, save
from r5common import LAST_DAY5, side_costs
from r35 import summary

OUT40 = ROOT / "results" / "round40"
N_TESTS40 = 104  # 103 tests in rounds 1 to 39 and the fund test, 1 idea here
ALPHA40 = 0.05 / N_TESTS40
HOLDS = (60, 120)
MIN_EVENTS = 30
MAX_MISSING = 0.10
MAX_LEFT_OVER = 0.10


@dataclass
class Split:
    isin: str
    col: int
    yahoo: int  # Yahoo's date
    ratio: float  # shares after over shares before
    ex: int  # day index of the ex-date, -1 if not found
    entry: int  # day index of the buying close (the ex-date)
    exits: dict[str, int]
    delist: int  # day index where the delisting loss is charged, -1 if none before the exit
    universe: bool
    why: str  # "" when placed


def ex_date(dates: np.ndarray, close: np.ndarray, j: int, d: int, ratio: float) -> int:
    """Round 8's rule: the day within 3 of Yahoo's date where close over the last close, times the ratio, is
    within 25% of 1, nearest Yahoo's date."""
    k = int(np.searchsorted(dates, d))
    best = -1
    for i in range(max(k - r8.SPLIT_WINDOW, 1), min(k + r8.SPLIT_WINDOW + 1, len(dates))):
        c = close[i, j]
        before = np.flatnonzero(np.isfinite(close[:i, j]))
        if not np.isfinite(c) or not len(before):
            continue
        pv = close[before[-1], j]
        if abs(c / pv * ratio - 1.0) < r8.SPLIT_MATCH and (best < 0 or abs(i - k) < abs(best - k)):
            best = i
    return best


def in_universe(s: r8.Signals, j: int, i: int) -> bool:
    k = int(np.searchsorted(s.me, i)) - 1  # the last month end strictly before day i
    return k >= 0 and j in set(s.elig.get(int(s.me[k]), np.zeros(0, np.int64)).tolist())


def place40(p: r8.Panel, s: r8.Signals, events: dict[str, list[tuple[int, float]]]) -> list[Split]:
    col = {k: j for j, k in enumerate(p.isin)}
    days = np.flatnonzero(p.have)
    out = []
    for isin, evs in sorted(events.items()):
        j = col.get(isin, -1)
        if j < 0:
            continue
        for d, ratio in evs:
            if d < p.dates[0] or d > LAST_DAY5:
                continue
            ex = ex_date(p.dates, p.close, j, d, ratio)
            at = ex if ex >= 0 else min(int(np.searchsorted(p.dates, d)), len(p.dates) - 1)
            uni = in_universe(s, j, at)
            k = int(np.searchsorted(days, ex)) if ex >= 0 else -1
            exits = {f"h{h}": int(days[k + h]) if k >= 0 and k + h < len(days) else -1 for h in HOLDS}
            why, delist = "", -1
            if not uni:
                why = "not in the universe"
            elif ex < 0:
                why = "no ex-date found"
            elif min(exits.values()) < 0:
                why = "after the data"
            else:
                last = int(p.last_traded[j])
                if last < max(exits.values()):
                    q = int(np.searchsorted(days, last)) + r8.MAX_FILL + 1
                    delist = int(days[q]) if q < len(days) else -1
            out.append(Split(isin, j, d, ratio, ex, ex, exits, delist, uni, why))
    return out


def book40(p: r8.Panel, events: list[Split], exit_name: str) -> np.ndarray:
    """Daily return on capital: open events in equal shares, less Nifty's close to close; a share that stops
    trading is charged round 8's delisting loss on the 6th trading day after its last close, and closed."""
    buy, sell = r8.stock_costs(p.cost_scale)
    fbuy, fsell = side_costs("nifty", p.cost_scale)
    expiry = set(p.expiry.tolist())
    live = []
    for n, e in enumerate(events):
        if e.why:
            continue
        b = e.exits[exit_name]
        gone = 0 <= e.delist <= b
        live.append((n, e.col, e.entry, e.delist if gone else b, gone))
    out = np.full(len(p.dates), np.nan)
    for i in np.flatnonzero(p.have):
        before = [(n, j, b, g) for n, j, a, b, g in live if a < i <= b]
        after = [n for n, _, a, b, _ in live if a <= i < b]
        r = 0.0
        if before:
            rs = [-r8.DELIST_LOSS if g and i == b else float(np.nan_to_num(p.ret[i, j])) for _, j, b, g in before]
            r = float(np.mean(rs)) - float(p.nifty_rc[i])
            if i in expiry:
                r -= fbuy + fsell
        w0 = {n: 1.0 / len(before) for n, *_ in before}
        w1 = {n: 1.0 / len(after) for n in after}
        cost = 0.0
        if set(w0) != set(w1):
            for n in set(w0) | set(w1):
                d = w1.get(n, 0.0) - w0.get(n, 0.0)
                cost += buy * max(d, 0.0) + sell * max(-d, 0.0)
        dh = float(bool(after)) - float(bool(before))
        cost += fsell * max(dh, 0.0) + fbuy * max(-dh, 0.0)
        out[i] = r - cost
    return out


def left_over(p: r8.Panel, s: r8.Signals, lo: int, hi: int) -> int:
    """Daily moves beyond 40% that no split explained, on shares in the universe, between dates lo and hi."""
    n = 0
    for i, j in p.big_at.tolist():
        if lo <= p.dates[i] <= hi and in_universe(s, int(j), int(i)):
            n += 1
    return n


def check40(p: r8.Panel, s: r8.Signals, events: list[Split]) -> dict[str, Any]:
    def window(lo: int, hi: int) -> dict[str, Any]:
        inside = [e for e in events if e.universe and lo <= e.yahoo <= hi]
        placed = [e for e in inside if not e.why]
        missing = 1.0 - len(placed) / len(inside) if inside else 1.0
        lefts = left_over(p, s, lo, hi)
        reasons: dict[str, int] = {}
        for e in inside:
            if e.why:
                reasons[e.why] = reasons.get(e.why, 0) + 1
        return {"in_universe": len(inside), "placed": len(placed), "missing_share": missing, "dropped": reasons,
                "left_over_moves": lefts, "left_over_share": lefts / max(len(placed), 1)}  # fmt: skip

    fit = window(*r8.FIT8)
    test = window(r8.TEST_START8, LAST_DAY5)
    by_year: dict[int, list[int]] = {}
    for e in events:
        if e.universe:
            v = by_year.setdefault(e.yahoo // 10000, [0, 0])
            v[0] += 1
            v[1] += int(not e.why)
    ok = all(
        w["placed"] >= MIN_EVENTS and w["missing_share"] <= MAX_MISSING and w["left_over_share"] <= MAX_LEFT_OVER
        for w in (fit, test)
    )
    return {"fit": fit, "test": test, "by_year": {str(y): {"in_universe": a, "placed": b}
            for y, (a, b) in sorted(by_year.items())}, "passes": ok}  # fmt: skip


def fit40(p: r8.Panel, events: list[Split]) -> dict[str, Any]:
    rows = []
    for h in HOLDS:
        st, b = summary(p, book40(p, events, f"h{h}"), *r8.FIT8)
        st.pop("monthly")
        n = sum(1 for e in events if not e.why and r8.FIT8[0] <= e.yahoo <= r8.FIT8[1])
        rows.append({"hold": h, **st, "beta": b, "events": n, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "after_split", "fit": list(r8.FIT8), "grid": rows, "qualifying": len(good), "frozen": frozen}


def passes40(st: dict[str, Any]) -> bool:
    return bool(st["mean_month"] > 0 and st["years_up"] * 2 > st["years"] and st["p_one_sided"] < ALPHA40)


def test40(p: r8.Panel, events: list[Split], rule: dict[str, Any]) -> dict[str, Any]:
    hi = int(p.dates[-1])
    x = f"h{rule['hold']}"

    def run(q: r8.Panel, lo: int, top: int) -> dict[str, Any]:
        return summary(q, book40(q, events, x), lo, top, rule["beta"])[0]

    main = run(p, r8.TEST_START8, hi)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(p, cost_scale=2.0), r8.TEST_START8, hi),
        "2017_2021": run(p, r8.TEST_START8, 20211231),
        "2022_on": run(p, 20220101, hi),
    }
    return {"idea": "after_split", "rule": {"hold": rule["hold"]}, "beta": rule["beta"],
            "test": [r8.TEST_START8, hi], **main, "bar": ALPHA40, "passes": passes40(main),
            "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT40.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    events = place40(p, s, r8.read_splits())
    if stage == "check":
        out = check40(p, s, events)
        save(OUT40 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT40 / "data_check.json").read_text())["passes"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        out = fit40(p, events)
        save(OUT40 / "after_split_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {"hold": fz["hold"], "params": ["hold"], "beta": fz["beta"],
                                          "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT40 / "frozen.json", {"after_split": frozen})
        for r in out["grid"]:
            print(r["hold"], r["events"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 3), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # fit years with no costs, a description only
        out = fit40(replace(p, cost_scale=0.0), events)
        rows = [{"hold": r["hold"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                for r in out["grid"]]  # fmt: skip
        save(OUT40 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT40 / "frozen.json").read_text())["after_split"]
        if rule is None:
            print("nothing frozen")
            return
        out = test40(p, events, rule)
        save(OUT40 / "after_split_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
