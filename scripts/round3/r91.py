"""Round 91: timing the Nifty with how closely its stocks move together (docs/round91_plan.md), idea 175.

The average pairwise correlation of stock futures' daily returns over 60 days; long the Nifty near future when it is
above its 250-day median, short below, read every H days and traded at the next close (METHOD rule 1).

Usage: python r91.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import longfo
import numpy as np
import r77
import r78
import r84
from pit import judge
from r3common import ROOT, save, summarise

OUT91 = ROOT / "results" / "round91"
N_TESTS91 = 175  # 174 tests to round 90, 1 idea here
ALPHA91 = 0.05 / N_TESTS91
WINDOW = 60
MIN_STOCKS = 50
FIT91 = (201103, 202012)
TEST91 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
GRID91 = [{"hold": h} for h in (5, 20)]


def avg_corr(r: np.ndarray) -> float:
    """Average pairwise correlation of the columns of r (days x stocks), from the variance of their average."""
    n = r.shape[1]
    if n < 2:
        return float("nan")
    sd = r.std(axis=0, ddof=1)
    vp = r.mean(axis=1).var(ddof=1)
    mv = float((sd**2).mean())
    ms = float(sd.mean())
    return float((vp - mv / n) / (ms * ms * (n - 1) / n))


def readings(p: r78.Panel) -> tuple[np.ndarray, np.ndarray]:
    """(average correlation, stocks used) for each day, from the WINDOW days to that day."""
    out = np.full(len(p.days), np.nan)
    cnt = np.zeros(len(p.days), dtype=int)
    for t in range(WINDOW, len(p.days)):
        w = p.ret[t - WINDOW + 1 : t + 1]
        ok = np.isfinite(w).all(axis=0)
        cnt[t] = int(ok.sum())
        if cnt[t] >= MIN_STOCKS:
            out[t] = avg_corr(w[:, ok])
    return out, cnt


def signal(x: np.ndarray) -> np.ndarray:
    med = r77.trailing_median(x, 250)
    s: np.ndarray = np.sign(x - med)
    s[~(np.isfinite(x) & np.isfinite(med))] = np.nan
    return s


def main(stage: str) -> None:
    OUT91.mkdir(parents=True, exist_ok=True)
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    p = r78.panel(longfo.load_long())
    assert np.array_equal(p.days, leg.days), "the stock and index calendars differ"
    x, cnt = readings(p)
    sig = signal(x)
    r84.FIT84 = FIT91  # round 84's runner fits beta on its own fit window; point it at this round's
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT91[0]) & (mo <= FIT91[1])
        share = float(np.isfinite(sig[k]).mean())
        dc: dict[str, Any] = {"share_with_reading": share, "median_stocks": float(np.median(cnt[k])),
                              "median_correlation": float(np.nanmedian(x[k])),
                              "passes_plan_check": share >= MIN_DAYS}  # fmt: skip
        save(OUT91 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT91 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID91:
            m, xs, _, beta, skip = r84.run(leg, sig, g["hold"], *FIT91, scale=scale)
            s = summarise(m, xs)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, xs)})
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT91 / "gross.json", {"correlation": [{"hold": w["hold"], "ann_return_before_costs": w["ann_return"],
                                                         "t_nw": w["t_nw"]} for w in rows]})  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        keys = ("hold", "beta", "sharpe", "t_nw", "ann_return")
        save(OUT91 / "fit.json", {"correlation": rows})
        save(OUT91 / "frozen.json", {"correlation": None if best is None else {k: best[k] for k in keys}})
        print("frozen", best is not None)
    elif stage == "test":
        rule = json.loads((OUT91 / "frozen.json").read_text())["correlation"]
        if rule is None:
            raise SystemExit("nothing frozen")
        h, b = int(rule["hold"]), float(rule["beta"])
        m, xs, _, _, _ = r84.run(leg, sig, h, *TEST91, beta=b)
        _, x15, _, _, _ = r84.run(leg, sig, h, *TEST91, scale=1.5, beta=b)
        v = judge(m, xs, x15, ALPHA91)
        save(OUT91 / "test.json", {"correlation": {"rule": rule, **v, "monthly": r77.pairs(m, xs)}})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
