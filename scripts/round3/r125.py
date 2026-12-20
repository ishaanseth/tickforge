"""Round 125: the dearest futures' carry, holding the shares and rolling the futures (docs/round125_plan.md), idea 215.

Rolls the day before each monthly expiry E: signal at E-2, trades at E-1, unwinds the futures at E'-1. Names stay
while in the top B*N by the annualised futures gap; shares are bought or sold only when a name enters or leaves.
Judged against the same period's trade before costs on every eligible name.

Usage: python r125.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np
import r10
from pit import judge
from r3common import ROOT, save, summarise
from r8 import stock_costs
from r10 import Ctx10, contract, price, side_cost10
from r124 import Divs, closes, div_yield, load_divs

OUT125 = ROOT / "results" / "round125"
N_TESTS125 = 215  # 214 tests to round 124, 1 idea here
ALPHA125 = 0.05 / N_TESTS125
FIT125 = (201607, 202012)
TEST125 = (202101, 202611)
MIN_PERIODS = 0.90
MAX_SKIP = 0.10
GRID125 = [{"n": n, "b": b} for n, b in product((10, 20), (1, 2))]


@dataclass(frozen=True)
class Roll:
    signal: int  # day index E - 2
    entry: int  # day index E - 1
    exit: int  # day index E' - 1
    expiry: int  # yyyymmdd of E'
    month: int  # yyyymm of E'


def rolls(c: Ctx10) -> list[Roll]:
    out = []
    for a, b in zip(c.expiries, c.expiries[1:], strict=False):
        if a - 2 >= 0 and a - 1 < b - 1:
            e = int(c.days[b])
            out.append(Roll(a - 2, a - 1, b - 1, e, e // 100))
    return out


Leg = tuple[float, float]  # (annualised gap at the signal, the period's return before costs)


def legs(c: Ctx10, r: Roll, divs: Divs, cache: dict[int, dict[str, float]]) -> dict[str, Leg]:
    for i in (r.signal, r.entry, r.exit):
        if i not in cache:
            cache[i] = closes(int(c.days[i]))
    s_s, s_a, s_b = cache[r.signal], cache[r.entry], cache[r.exit]
    days = float(r10._days(np.array([float(r.expiry)]))[0] - r10._days(np.array([float(c.days[r.signal])]))[0])
    out: dict[str, Leg] = {}
    for sym, fut in c.fut[r.signal].items():
        f_s = price(contract(fut, r.expiry))
        row_a = contract(c.fut[r.entry].get(sym), r.expiry)
        f_b = price(contract(c.fut[r.exit].get(sym), r.expiry))
        if row_a is None or not row_a[3] > 0 or days <= 0 or not all(sym in s for s in (s_s, s_a, s_b)):
            continue
        f_a = price(row_a)
        if not (math.isfinite(f_s) and math.isfinite(f_a) and math.isfinite(f_b)):
            continue
        gap = (f_s / s_s[sym] - 1.0) * 365.0 / days
        ret = (f_a / s_a[sym] - 1.0) - (f_b / s_b[sym] - 1.0) + div_yield(divs, sym, int(c.days[r.entry]),
                                                                          int(c.days[r.exit]))  # fmt: skip
        if abs(ret) > 0.2 or abs(f_a / s_a[sym] - 1.0) > 0.2:  # a mismatched share and future, not a price
            continue
        out[sym] = (gap, ret)
    return out


def choose(lg: dict[str, Leg], held: list[str], n: int, b: int) -> list[str]:
    """Keep held names ranked in the top b*n by gap, then fill to n with the best names not held."""
    ranked = [s for s, _ in sorted(lg.items(), key=lambda x: (-x[1][0], x[0]))]
    top = set(ranked[: b * n])
    keep = [s for s in held if s in top][:n]
    for s in ranked:
        if len(keep) >= n:
            break
        if s not in keep:
            keep.append(s)
    return sorted(keep)


Result = tuple[np.ndarray, np.ndarray, np.ndarray, int, float]


def run(c: Ctx10, rs: list[Roll], divs: Divs, n: int, b: int, lo: int, hi: int, scale: float = 1.0,
        cache: dict[int, dict[str, float]] | None = None) -> Result:  # fmt: skip
    """(months, book net less the market's carry, book net, periods skipped, mean share of names changed)."""
    cache = {} if cache is None else cache
    buy, sell = stock_costs(scale)
    roll = side_cost10(scale)
    rows, skipped, changed = [], 0, []
    held: list[str] = []
    for r in rs:
        if r.month > hi:
            break
        lg = legs(c, r, divs, cache)
        if len(lg) < 4 * n:  # flat: any shares held are sold
            cost_out = sell * len(held) / n
            held = []
            if lo <= r.month:
                skipped += 1
                rows.append((r.month, -cost_out, -cost_out))
            continue
        new = choose(lg, held, n, b)
        enters = len(set(new) - set(held))
        leaves = len(set(held) - set(new))
        cost = roll + (enters * buy + leaves * sell) / n
        book = float(np.mean([lg[s][1] for s in new])) - cost
        market = float(np.mean([x[1] for x in lg.values()]))
        held = new
        if lo <= r.month:
            rows.append((r.month, book - market, book))
            changed.append(enters / n)
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped, float(np.mean(changed)) if changed else math.nan


def main(stage: str) -> None:
    OUT125.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    rs = rolls(c)
    divs = load_divs(c)
    cache: dict[int, dict[str, float]] = {}
    if stage == "check":
        counts = [len(legs(c, r, divs, cache)) for r in rs if FIT125[0] <= r.month <= FIT125[1]]
        res: dict[str, Any] = {"periods": len(counts), "median_eligible": float(np.median(counts)),
                               "min_eligible": int(min(counts))}  # fmt: skip
        for n in (10, 20):
            share = sum(1 for k in counts if k >= 4 * n) / len(counts)
            res[f"N{n}"] = {"share_with_4n": share, "ok": share >= MIN_PERIODS}
        res["passes_plan_check"] = any(res[f"N{n}"]["ok"] for n in (10, 20))
        save(OUT125 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT125 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [g for g in GRID125 if dc[f"N{g['n']}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in grid:
            m, x, book, skipped, turn = run(c, rs, divs, g["n"], g["b"], *FIT125, scale=scale, cache=cache)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / max(len(m), 1) <= MAX_SKIP)
            monthly = [[int(a), float(v)] for a, v in zip(m, x, strict=True)]
            rows.append({**g, **s, "book_ann_return": float(book.mean() * 12), "skipped": skipped,
                         "names_changed": turn, "qualifies": qual, "monthly": monthly})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(float(book.mean() * 12), 4), round(turn, 3))  # fmt: skip
        if stage == "gross":
            save(OUT125 / "gross.json", [{"n": w["n"], "b": w["b"], "ann_return_before_costs": w["ann_return"],
                                          "t_nw": w["t_nw"], "book_ann_return": w["book_ann_return"]}
                                         for w in rows])  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("n", "b", "sharpe", "t_nw", "ann_return")}
        save(OUT125 / "fit.json", {"grid": rows})
        save(OUT125 / "frozen.json", {"rolled_carry": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT125 / "frozen.json").read_text())["rolled_carry"]
        if rule is None:
            raise SystemExit("nothing frozen")
        n, b = int(rule["n"]), int(rule["b"])
        m, x, book, _, turn = run(c, rs, divs, n, b, *TEST125, cache=cache)
        _, x15, _, _, _ = run(c, rs, divs, n, b, *TEST125, scale=1.5, cache=cache)
        _, x2, _, _, _ = run(c, rs, divs, n, b, *TEST125, scale=2.0, cache=cache)
        v = judge(m, x, x15, ALPHA125)
        monthly = [[int(a), float(y)] for a, y in zip(m, x, strict=True)]
        halves = {"2021_2023": float(x[m <= 202312].mean() * 12), "2024_on": float(x[m >= 202401].mean() * 12)}
        save(OUT125 / "test.json", {"rule": rule, **v, "book_ann_return": float(book.mean() * 12),
                                    "twice_costs": summarise(m, x2), "names_changed": turn, **halves,
                                    "monthly": monthly})  # fmt: skip
        print({k: v[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "p_bootstrap", "years_up", "years",
                                 "passes")}, halves)  # fmt: skip
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
