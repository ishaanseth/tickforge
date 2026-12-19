"""Round 90: the index futures' premium as a crowding sign (docs/round90_plan.md), idea 174.

For Nifty and Bank Nifty: the near future's annualised premium over the index. Short the future when the premium is
above its 250-day median, long below; read every H days and traded at the next close (METHOD rule 1).

Usage: python r90.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise
from r5common import DATA5, read

OUT90 = ROOT / "results" / "round90"
N_TESTS90 = 174  # 173 tests to round 89, 1 idea here
ALPHA90 = 0.05 / N_TESTS90
INDEX = {"NIFTY": "nifty", "BANKNIFTY": "bank"}
MIN_CAL_DAYS = 5
MEDIAN_DAYS = 250
FIT90 = (201102, 202012)
TEST90 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
GRID90 = [{"hold": h} for h in (5, 20)]


def _dt(d: int) -> date:
    return date(d // 10000, d // 100 % 100, d % 100)


def premium(days: list[int], book: list[r77.Day77], sym: str) -> np.ndarray:
    d5, _, c5 = read(INDEX[sym], DATA5)
    spot = dict(zip(d5.tolist(), c5.tolist(), strict=True))
    out = np.full(len(days), np.nan)
    for i, (d, b) in enumerate(zip(days, book, strict=True)):
        rows, s = b.fut.get(sym), spot.get(d)
        if rows is None or not s or not np.isfinite(s):
            continue
        for e, cl, _, _ in rows:
            gap = (_dt(int(e)) - _dt(d)).days
            if gap >= MIN_CAL_DAYS and cl > 0:
                out[i] = (cl / s - 1.0) * 365.0 / gap
                break
    return out


def signal(x: np.ndarray) -> np.ndarray:
    med = r77.trailing_median(x, MEDIAN_DAYS)
    s: np.ndarray = -np.sign(x - med)
    s[~(np.isfinite(x) & np.isfinite(med))] = np.nan
    return s


def run(legs: dict[str, r77.Leg], sigs: dict[str, np.ndarray], hold: int, lo: int, hi: int, scale: float = 1.0,
        betas: dict[str, float] | None = None) -> tuple[np.ndarray, np.ndarray, dict[str, float], float]:  # fmt: skip
    per: dict[str, dict[int, float]] = {}
    out_b: dict[str, float] = {}
    skips = []
    for sym, leg in legs.items():
        pos = r77.positions(sigs[sym], hold)
        if betas is None:
            fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT90), r77.market_monthly(leg, *FIT90)
            ks = sorted(fr)
            out_b[sym] = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
        else:
            out_b[sym] = betas[sym]
        r, m = r77.monthly(leg, r77.daily_net(leg, pos, scale), lo, hi), r77.market_monthly(leg, lo, hi)
        per[sym] = {k: r[k] - out_b[sym] * m[k] for k in r}
        reading = np.zeros(len(pos), dtype=bool)
        reading[::hold] = True
        skips.append(r77.skipped(leg, sigs[sym], lo, hi, reading))
    months = sorted(set().union(*[set(v) for v in per.values()]))
    x = np.array([np.mean([v[k] for v in per.values() if k in v]) for k in months])
    return np.array(months, dtype=np.int64), x, out_b, float(max(skips))


def main(stage: str) -> None:
    OUT90.mkdir(parents=True, exist_ok=True)
    days, book, legs = r77.load()
    prem = {s: premium(days, book, s) for s in legs}
    sigs = {s: signal(prem[s]) for s in legs}
    if stage == "check":
        mo = np.array(days) // 100
        k = (mo >= FIT90[0]) & (mo <= FIT90[1])
        dc: dict[str, Any] = {s: {"share_with_reading": float(np.isfinite(sigs[s][k]).mean()),
                                  "median_premium": float(np.nanmedian(prem[s][k]))} for s in legs}  # fmt: skip
        dc["passes_plan_check"] = all(v["share_with_reading"] >= MIN_DAYS for v in dc.values())
        save(OUT90 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT90 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID90:
            m, x, b, skip = run(legs, sigs, g["hold"], *FIT90, scale=scale)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
            rows.append({**g, **s, "betas": b, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], b)
        if stage == "gross":
            save(OUT90 / "gross.json", {"premium": [{"hold": w["hold"], "ann_return_before_costs": w["ann_return"],
                                                     "t_nw": w["t_nw"]} for w in rows]})  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        keys = ("hold", "betas", "sharpe", "t_nw", "ann_return")
        frozen = {"premium": None if best is None else {k: best[k] for k in keys}}
        save(OUT90 / "fit.json", {"premium": rows})
        save(OUT90 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT90 / "frozen.json").read_text())["premium"]
        if rule is None:
            raise SystemExit("nothing frozen")
        h, b = int(rule["hold"]), rule["betas"]
        m, x, _, _ = run(legs, sigs, h, *TEST90, betas=b)
        _, x15, _, _ = run(legs, sigs, h, *TEST90, scale=1.5, betas=b)
        v = judge(m, x, x15, ALPHA90)
        save(OUT90 / "test.json", {"premium": {"rule": rule, **v, "monthly": r77.pairs(m, x)}})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
