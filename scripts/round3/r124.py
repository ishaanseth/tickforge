"""Round 124: cash-and-carry on the dearest stock futures (docs/round124_plan.md), idea 214.

At each monthly expiry t, rank shares by the annualised gap between the next-month stock future and the share; at
t + 1's closes buy the N dearest-future shares and sell their futures, held to expiry, where the future settles at the
share's close. Judged against the same trade before costs on every eligible name.

Usage: python r124.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r10
import r103
from pit import judge
from r3common import ROOT, save, summarise
from r5common import BROKERAGE, GST, NSE_TXN, SEBI, STT_SELL
from r8 import NSE_CASH, STT_CASH, read_cm, stock_costs
from r10 import SLIP10, Ctx10, Period10, contract, price

OUT124 = ROOT / "results" / "round124"
N_TESTS124 = 214  # 213 tests to round 123, 1 idea here
ALPHA124 = 0.05 / N_TESTS124
FIT124 = (201607, 202012)
TEST124 = (202101, 202611)
MAX_DIV = 0.02
MIN_PERIODS = 0.90
MAX_SKIP = 0.10
NS = (10, 20)

Divs = dict[str, tuple[np.ndarray, np.ndarray, list[tuple[int, float]]]]


def trade_cost(scale: float = 1.0) -> float:
    """Buy the shares, sell the future, and delivery tax at expiry, per rupee."""
    fut_sell = STT_SELL + (NSE_TXN + SEBI + BROKERAGE) * (1 + GST) + SLIP10
    delivery = STT_CASH + (NSE_CASH + SEBI) * (1 + GST)
    return scale * (stock_costs(1.0)[0] + fut_sell + delivery)


def closes(d: int) -> dict[str, float]:
    rows = read_cm(d) or []
    return {r.symbol: r.close for r in rows if r.series == "EQ"}


def div_yield(divs: Divs, sym: str, lo: int, hi: int) -> float:
    """Ordinary dividends with ex-dates after lo and on or before hi, as a share of Yahoo's close the day before."""
    s = divs.get(sym)
    if s is None:
        return 0.0
    d, cl, ev = s
    out = 0.0
    for x, a in ev:
        if lo < x <= hi:
            j = int(np.searchsorted(d, x, side="left")) - 1
            if j >= 0 and cl[j] > 0 and a / cl[j] <= MAX_DIV:
                out += a / float(cl[j])
    return out


def legs(c: Ctx10, p: Period10, divs: Divs, cache: dict[int, dict[str, float]]) -> list[tuple[float, str, float]]:
    """(annualised gap at t, symbol, locked return from t + 1 to expiry before costs) for eligible names."""
    for i in (p.signal, p.entry):
        if i not in cache:
            cache[i] = closes(int(c.days[i]))
    s_t, s_e = cache[p.signal], cache[p.entry]
    days = float(r10._days(np.array([float(p.expiry)]))[0] - r10._days(np.array([float(c.days[p.signal])]))[0])
    out = []
    for sym, fut in c.fut[p.signal].items():
        f_t = price(contract(fut, p.expiry))
        row_e = contract(c.fut[p.entry].get(sym), p.expiry)
        if row_e is None or not row_e[3] > 0 or sym not in s_t or sym not in s_e or days <= 0:
            continue
        f_e = price(row_e)
        if not (math.isfinite(f_t) and math.isfinite(f_e)):
            continue
        gap = (f_t / s_t[sym] - 1.0) * 365.0 / days
        locked = f_e / s_e[sym] - 1.0 + div_yield(divs, sym, int(c.days[p.entry]), p.expiry)
        if abs(locked) > 0.2:  # a mismatched share and future (a corporate action), not a price
            continue
        out.append((gap, sym, locked))
    return sorted(out, key=lambda x: (-x[0], x[1]))


Result = tuple[np.ndarray, np.ndarray, np.ndarray, int]


def run(c: Ctx10, ps: list[Period10], divs: Divs, n: int, lo: int, hi: int, scale: float = 1.0,
        cache: dict[int, dict[str, float]] | None = None) -> Result:  # fmt: skip
    """(months, book net less the market's carry, book net, periods skipped)."""
    cache = {} if cache is None else cache
    cost = trade_cost(scale)
    rows, skipped = [], 0
    for p in ps:
        if not lo <= p.month <= hi:
            continue
        lg = legs(c, p, divs, cache)
        if len(lg) < 4 * n:
            skipped += 1
            rows.append((p.month, 0.0, 0.0))
            continue
        book = float(np.mean([x[2] for x in lg[:n]])) - cost
        rows.append((p.month, book - float(np.mean([x[2] for x in lg])), book))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped


def load_divs(c: Ctx10) -> Divs:
    out: Divs = {}
    syms = {s for day in c.fut for s in day}
    for s in syms:
        path = ROOT / "data" / "div103" / f"{s}.json"
        if path.exists():
            got = r103.parse(json.loads(path.read_text()))
            if got is not None:
                out[s] = got
    return out


def main(stage: str) -> None:
    OUT124.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    divs = load_divs(c)
    cache: dict[int, dict[str, float]] = {}
    if stage == "check":
        counts = [len(legs(c, p, divs, cache)) for p in ps if FIT124[0] <= p.month <= FIT124[1]]
        res: dict[str, Any] = {"periods": len(counts), "median_eligible": float(np.median(counts)),
                               "min_eligible": int(min(counts))}  # fmt: skip
        for n in NS:
            share = sum(1 for k in counts if k >= 4 * n) / len(counts)
            res[f"N{n}"] = {"share_with_4n": share, "ok": share >= MIN_PERIODS}
        res["passes_plan_check"] = any(res[f"N{n}"]["ok"] for n in NS)
        save(OUT124 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT124 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [n for n in NS if dc[f"N{n}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for n in grid:
            m, x, book, skipped = run(c, ps, divs, n, *FIT124, scale=scale, cache=cache)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / max(len(m), 1) <= MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, x, strict=True)]
            rows.append({"n": n, **s, "book_ann_return": float(book.mean() * 12), "skipped": skipped,
                         "qualifies": qual, "monthly": monthly})  # fmt: skip
            print(stage, n, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(float(book.mean() * 12), 4))  # fmt: skip
        if stage == "gross":
            save(OUT124 / "gross.json", [{"n": w["n"], "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"],
                                          "book_ann_return": w["book_ann_return"]} for w in rows])  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("n", "sharpe", "t_nw", "ann_return")}
        save(OUT124 / "fit.json", {"grid": rows})
        save(OUT124 / "frozen.json", {"dear_carry": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT124 / "frozen.json").read_text())["dear_carry"]
        if rule is None:
            raise SystemExit("nothing frozen")
        n = int(rule["n"])
        m, x, book, _ = run(c, ps, divs, n, *TEST124, cache=cache)
        _, x15, _, _ = run(c, ps, divs, n, *TEST124, scale=1.5, cache=cache)
        v = judge(m, x, x15, ALPHA124)
        monthly = [[int(a), float(b)] for a, b in zip(m, x, strict=True)]
        save(OUT124 / "test.json", {"rule": rule, **v, "book_ann_return": float(book.mean() * 12), "monthly": monthly})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
