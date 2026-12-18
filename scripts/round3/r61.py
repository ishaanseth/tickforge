"""Round 61: the month's winners on the day before the monthly expiry (docs/round61_plan.md), idea 125.

On the trading day before each monthly stock expiry, buy the near-month futures of the shares that rose most over
the month (or the last 5 days) and sell those that rose least, closing at the expiry's close. Judged as it is.

Usage: python r61.py fit | gross | test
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
from r3common import ROOT, save, summarise
from r10 import CA_GAP, MAX_FUT_MOVE, Ctx10, contract, price, side_cost10

OUT61 = ROOT / "results" / "round61"
N_TESTS61 = 125  # 124 tests in rounds 1 to 60 and the fund test, 1 idea here
ALPHA61 = 0.05 / N_TESTS61
LOOKS = ("month", "5d")
NS = (20, 40)
MAX_SKIP = 0.10
FIT61 = (201607, 202012)
TEST61 = (202101, 202611)
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")


@dataclass(frozen=True)
class Month61:
    month: int
    score: dict[str, float]  # share -> compounded return over the look-back
    ret: dict[str, float]  # share -> near future's return from the signal close to the expiry close


def compounded(r: np.ndarray | None, lo: int, hi: int) -> float:
    """Growth over day spans lo..hi inclusive, less 1; NaN if any day is missing."""
    if r is None or lo < 1 or hi < lo:
        return math.nan
    x = r[lo : hi + 1]
    return float(np.prod(1.0 + x) - 1.0) if np.isfinite(x).all() else math.nan


def last_move(f0: float, f1: float, cash: float) -> float:
    """The future's move with round 10's corporate-action rule; NaN to leave the share out."""
    if not (math.isfinite(f0) and math.isfinite(f1)):
        return math.nan
    r = f1 / f0 - 1.0
    if math.isfinite(cash):
        return cash if abs(r - cash) > CA_GAP else r
    return math.nan if abs(r) > MAX_FUT_MOVE else r


def months61(c: Ctx10, look: str) -> list[Month61]:
    out = []
    for a, e in zip(c.expiries, c.expiries[1:], strict=False):
        s = e - 1
        if s <= a:
            continue
        lo = a + 1 if look == "month" else s - 4
        ex = int(c.days[e])
        score, ret = {}, {}
        for sym, fut in c.fut[s].items():
            r = last_move(price(contract(fut, ex)), price(contract(c.fut[e].get(sym), ex)),
                          float(c.cash[sym][e]) if sym in c.cash else math.nan)  # fmt: skip
            sc = compounded(c.cash.get(sym), lo, s)
            if math.isfinite(r) and math.isfinite(sc):
                score[sym], ret[sym] = sc, r
        out.append(Month61(ex // 100, score, ret))
    return out


def book61(m: Month61, n: int, cost: float) -> tuple[float, float, float] | None:
    cand = sorted(((v, s) for s, v in m.score.items()), key=lambda x: (-x[0], x[1]))
    if len(cand) < 4 * n:
        return None
    lg = float(np.mean([m.ret[s] for _, s in cand[:n]])) - cost
    sh = -float(np.mean([m.ret[s] for _, s in cand[-n:]])) - cost
    return lg + sh, lg, sh


def run61(ms: list[Month61], n: int, lo: int, hi: int, scale: float = 1.0) -> dict[str, Any]:
    cost = side_cost10(scale)
    months, net, lgs, shs, skipped = [], [], [], [], 0
    for m in ms:
        if not lo <= m.month <= hi:
            continue
        b = book61(m, n, cost)
        months.append(m.month)
        if b is None:
            skipped += 1
            b = (0.0, 0.0, 0.0)
        net.append(b[0])
        lgs.append(b[1])
        shs.append(b[2])
    mo = np.array(months, dtype=np.int64)
    x = np.array(net)
    return {**summarise(mo, x), "skipped": skipped, "skip_share": skipped / max(len(months), 1),
            "long": summarise(mo, np.array(lgs)), "short": summarise(mo, np.array(shs)),
            "months_up": float(np.mean(x > 0)) if len(x) else math.nan,
            "series": [[int(a), float(b)] for a, b in zip(mo, x, strict=True)]}  # fmt: skip


def main(stage: str) -> None:
    OUT61.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ms = {look: months61(c, look) for look in LOOKS}
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for look, n in product(LOOKS, NS):
            s = run61(ms[look], n, *FIT61, scale=scale)
            ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and s["skip_share"] <= MAX_SKIP)
            rows.append({"look": look, "n": n, "qualifies": ok,
                         **{k: v for k, v in s.items() if k not in ("series", "long", "short")}})  # fmt: skip
        if stage == "gross":  # the fit years with no costs, a description only
            save(OUT61 / "gross.json", [{"look": w["look"], "n": w["n"], "ann_return_before_costs": w["ann_return"],
                                         "t_nw": w["t_nw"], "sharpe": w["sharpe"]} for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen = None if best is None else {k: best[k] for k in ("look", "n", "sharpe", "t_nw", "ann_return")}
            save(OUT61 / "fit.json", {"grid": rows})
            save(OUT61 / "frozen.json", {"month_winners": frozen})
            print("frozen", frozen)
        for w in rows:
            print(w["look"], w["n"], round(w["ann_return"], 4), round(w["sharpe"], 2), round(w["t_nw"], 2),
                  w["years_up"], w["years"], w["skipped"], round(w["months_up"], 2))  # fmt: skip
    elif stage == "test":
        rule = json.loads((OUT61 / "frozen.json").read_text())["month_winners"]
        if rule is None:
            raise SystemExit("nothing frozen")
        look, n = str(rule["look"]), int(rule["n"])
        s = run61(ms[look], n, *TEST61)
        checks: dict[str, Any] = {}
        for tag, scale in (("double_costs", 2.0), ("before_costs", 0.0)):
            checks[tag] = {k: run61(ms[look], n, *TEST61, scale=scale)[k] for k in KEEP}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: run61(ms[look], n, lo, hi)[k] for k in KEEP}
        checks["long"] = {k: s["long"][k] for k in KEEP}
        checks["short"] = {k: s["short"][k] for k in KEEP}
        checks["months_up"] = s["months_up"]
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA61)
        res: dict[str, Any] = {"rule": rule, **{k: v for k, v in s.items() if k not in ("long", "short")},
                               "bar": ALPHA61, "passes": passes, "checks": checks}  # fmt: skip
        save(OUT61 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
