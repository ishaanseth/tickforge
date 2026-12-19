"""Round 84: timing the Nifty with the variance risk premium (docs/round84_plan.md), idea 165.

VRP = India VIX squared less the Nifty's realised variance over 20 days. Long the Nifty near future when VRP is above
its 250-day median, short below, read every H days and traded at the next close (METHOD rule 1).

Usage: python r84.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise
from r5common import DATA5, read

OUT84 = ROOT / "results" / "round84"
N_TESTS84 = 165  # 164 tests to round 83, 1 idea here
ALPHA84 = 0.05 / N_TESTS84
RV_DAYS = 20
MEDIAN_DAYS = 250
FIT84 = (201002, 202012)
TEST84 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
GRID84 = [{"hold": h} for h in (5, 20)]


def vrp_series() -> tuple[np.ndarray, np.ndarray]:
    """(dates, VRP) on the Nifty's own trading days, NaN where VIX or the 20-day window is missing."""
    nd, _, nc = read("nifty", DATA5)
    vd, _, vc = read("vix", DATA5)
    lr = np.r_[np.nan, np.diff(np.log(nc))]
    rv = np.full(len(nd), np.nan)
    for t in range(RV_DAYS, len(nd)):
        w = lr[t - RV_DAYS + 1 : t + 1]
        if np.isfinite(w).all():
            rv[t] = 252.0 * float(np.mean(w**2))
    vix = dict(zip(vd.tolist(), vc.tolist(), strict=True))
    iv = np.array([vix.get(int(d), np.nan) for d in nd]) / 100.0
    return nd, iv**2 - rv


def signal(days: np.ndarray, vd: np.ndarray, vrp: np.ndarray) -> np.ndarray:
    """On each F&O day: +1 above the median of the previous MEDIAN_DAYS readings, -1 below, NaN unknown."""
    med = r77.trailing_median(vrp, MEDIAN_DAYS)
    s = np.sign(vrp - med)
    s[~(np.isfinite(vrp) & np.isfinite(med))] = np.nan
    at = dict(zip(vd.tolist(), s.tolist(), strict=True))
    return np.array([at.get(int(d), np.nan) for d in days])


def run(leg: r77.Leg, sig: np.ndarray, hold: int, lo: int, hi: int, scale: float = 1.0,
        beta: float | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:  # fmt: skip
    pos = r77.positions(sig, hold)
    net = r77.daily_net(leg, pos, scale)
    if beta is None:
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT84), r77.market_monthly(leg, *FIT84)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, net, lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    reading = np.zeros(len(sig), dtype=bool)
    reading[::hold] = True
    return (np.array(ks, dtype=np.int64), np.array([r[k] - beta * m[k] for k in ks]), np.array([r[k] for k in ks]),
            beta, r77.skipped(leg, sig, lo, hi, reading))  # fmt: skip


def main(stage: str) -> None:
    OUT84.mkdir(parents=True, exist_ok=True)
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    vd, vrp = vrp_series()
    sig = signal(leg.days, vd, vrp)
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT84[0]) & (mo <= FIT84[1])
        share = float(np.isfinite(sig[k]).mean())
        dc = {"fit_days": int(k.sum()), "share_with_reading": share, "passes_plan_check": share >= MIN_DAYS}
        save(OUT84 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT84 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID84:
            m, x, _, beta, skip = run(leg, sig, g["hold"], *FIT84, scale=scale)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT84 / "gross.json", {"vrp": [{"hold": w["hold"], "ann_return_before_costs": w["ann_return"],
                                                 "t_nw": w["t_nw"]} for w in rows]})  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        frozen = {"vrp": None if best is None else {k: best[k] for k in ("hold", "beta", "sharpe", "t_nw",
                                                                          "ann_return")}}  # fmt: skip
        save(OUT84 / "fit.json", {"vrp": rows})
        save(OUT84 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT84 / "frozen.json").read_text())["vrp"]
        if rule is None:
            raise SystemExit("nothing frozen")
        h, b = int(rule["hold"]), float(rule["beta"])
        m, x, raw, _, _ = run(leg, sig, h, *TEST84, beta=b)
        _, x15, _, _, _ = run(leg, sig, h, *TEST84, scale=1.5, beta=b)
        v = judge(m, x, x15, ALPHA84)
        split: dict[str, Any] = {"before_beta": summarise(m, raw)["ann_return"]}
        res = {"vrp": {"rule": rule, **v, "split": split, "monthly": r77.pairs(m, x)}}
        save(OUT84 / "test.json", res)
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
