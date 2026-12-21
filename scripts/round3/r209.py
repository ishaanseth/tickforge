"""Round 209: implied correlation, carried over days with no file (docs/round209_plan.md), idea 299.

Round 208's Nifty timing rule, with each day that has no F&O file taking the last reading of the previous 5 trading
days.

Usage: python r209.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r77
import r208
from pit import judge
from r3common import ROOT, save, summarise
from r107 import load107

OUT209 = ROOT / "results" / "round209"
N_TESTS209 = 299  # 298 tests to round 208, 1 idea here
ALPHA209 = 0.05 / N_TESTS209
CARRY = 5
FIT209, TEST209 = r208.FIT208, r208.TEST208
GRID209 = r208.GRID208


def carried(days: list[int], rho: np.ndarray, has_file: set[int], carry: int = CARRY) -> np.ndarray:
    """rho, with each day lacking a file taking the last reading of the previous `carry` days."""
    out = rho.copy()
    for j, d in enumerate(days):
        if d in has_file:
            continue
        for i in range(j - 1, max(-1, j - 1 - carry), -1):
            if math.isfinite(rho[i]):
                out[j] = rho[i]
                break
    return out


def run(leg: r77.Leg, sig: np.ndarray, hold: int, lo: int, hi: int, scale: float = 1.0,
        beta: float | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:  # fmt: skip
    pos = r77.positions(sig, hold)
    net = r77.daily_net(leg, pos, scale)
    if beta is None:
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT209), r77.market_monthly(leg, *FIT209)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, net, lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    reading = np.zeros(len(sig), dtype=bool)
    reading[::hold] = True
    return (np.array(ks, dtype=np.int64), np.array([r[k] - beta * m[k] for k in ks]), np.array([r[k] for k in ks]),
            beta, r77.skipped(leg, sig, lo, hi, reading))  # fmt: skip


def main(stage: str) -> None:
    OUT209.mkdir(parents=True, exist_ok=True)
    days, _, legs = r77.load()
    leg = legs["NIFTY"]
    book = r208.read208()
    rho = carried(days, r208.readings(days, book, load107()), set(book))
    sig = r208.signal(rho)
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT209[0]) & (mo <= FIT209[1])
        dc: dict[str, Any] = {"share_with_reading": float(np.isfinite(sig[k]).mean()),
                              "median_rho": float(np.nanmedian(rho[k]))}  # fmt: skip
        dc["passes_plan_check"] = bool(dc["share_with_reading"] >= r208.MIN_DAYS)
        save(OUT209 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT209 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID209:
            m, x, _, beta, skip = run(leg, sig, g["hold"], *FIT209, scale=scale)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= r208.MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(skip, 3),
                  round(beta, 3))  # fmt: skip
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("hold", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT209 / f"{stage}.json", {"grid": rows, "frozen": frozen if stage == "fit" else None})
        if stage == "fit":
            save(OUT209 / "frozen.json", {"icorr": frozen})
        return
    if stage == "test":
        fz = json.loads((OUT209 / "frozen.json").read_text())["icorr"]
        if not fz:
            print("nothing frozen")
            return
        m, x, _, _, skip = run(leg, sig, fz["hold"], *TEST209, beta=fz["beta"])
        _, x15, _, _, _ = run(leg, sig, fz["hold"], *TEST209, scale=1.5, beta=fz["beta"])
        res = judge(m, x, x15, ALPHA209)
        res.update({"rule": fz, "skipped": skip, "monthly": r77.pairs(m, x)})
        save(OUT209 / "test.json", res)
        print({k: v for k, v in res.items() if k != "monthly"})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
