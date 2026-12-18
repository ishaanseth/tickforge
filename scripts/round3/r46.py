"""Round 46: residual momentum (docs/round46_plan.md), idea 110.

Round 8's machine (the 200 most traded NSE shares, the top N bought each month end against a short in Nifty, round
8's costs, fit 2009-2016, test from 2017) with one score: over the trading days of months t-11 to t-1, the intercept
of the share's daily return regressed on Nifty's, divided by the standard deviation of the residuals.

Usage: python r46.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r8
from r3common import ROOT, Point, monthly, qualifies, save, summarise
from r8 import FIT8, TEST_START8, Panel, Signals, beyond8, book8, grid, pick

OUT46 = ROOT / "results" / "round46"
N_TESTS46 = 110  # 109 tests in rounds 1 to 45 and the fund test, 1 idea here
ALPHA46 = 0.05 / N_TESTS46
FORM = 12  # the window starts after the month end FORM months back
SKIP = 1  # and ends at the month end SKIP months back
MIN_SHARE = 0.9
GRID46: list[Point] = grid(n=(20, 40))
CHECK_FROM = 200901


def resid_mom(p: Panel, s: Signals, k: int) -> np.ndarray:
    """Intercept over residual standard deviation, daily returns on Nifty's, over the days after month end k - FORM
    up to month end k - SKIP."""
    out = np.full(len(p.isin), np.nan)
    if k < FORM:
        return out
    a, b = int(s.me[k - FORM]), int(s.me[k - SKIP])
    days = np.flatnonzero(p.have[a + 1 : b + 1]) + a + 1
    m = p.nifty_rc[days].astype(np.float64)
    r = p.ret[days].astype(np.float64)
    need = MIN_SHARE * len(days)
    for j in np.flatnonzero(np.isfinite(r).sum(axis=0) >= need):
        ok = np.isfinite(r[:, j]) & np.isfinite(m)
        if ok.sum() < need:
            continue
        x, y = m[ok], r[ok, j]
        xc = x - x.mean()
        vx = float(xc @ xc)
        beta = float(xc @ (y - y.mean())) / vx if vx > 0 else 0.0
        alpha = float(y.mean() - beta * x.mean())
        e = y - alpha - beta * x
        sd = float(e.std(ddof=2))
        if sd > 0:
            out[j] = alpha / sd
    return out


def picks46(p: Panel, s: Signals, q: Point) -> dict[int, np.ndarray]:
    """Month end -> the N picks, only where at least 2N eligible stocks have a score."""
    n = int(q["n"])
    out = {}
    for k, t in enumerate(s.me):
        el = s.elig[int(t)]
        if not len(el):
            continue
        sc = resid_mom(p, s, k)
        if int(np.isfinite(sc[el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc, el, n)
    return out


def check46(p: Panel, s: Signals) -> dict[str, Any]:
    ym = p.dates[s.me] // 100
    step = np.diff((ym // 100) * 12 + ym % 100)
    consecutive = bool((step == 1).all())
    rows = [k for k in range(len(s.me)) if CHECK_FROM <= ym[k] <= FIT8[1] // 100 - 1]
    counts = [int(np.isfinite(resid_mom(p, s, k)[s.elig[int(s.me[k])]]).sum()) for k in rows]
    share = sum(1 for c in counts if c >= 80) / max(len(counts), 1)
    first = next((int(ym[k]) for k in range(len(s.me)) if np.isfinite(resid_mom(p, s, k)).any()), None)
    return {"month_ends": len(s.me), "consecutive_months": consecutive, "checked_month_ends": len(rows),
            "first_scored_month": first, "median_scored": float(np.median(counts)), "min_scored": min(counts),
            "share_80_or_more": share, "passes_plan_check": bool(consecutive and share >= 0.9)}  # fmt: skip


def fit46(p: Panel, s: Signals) -> dict[str, Any]:
    rows = []
    for q in GRID46:
        bk = book8(p, picks46(p, s, q))
        ms, x, b = beyond8(p, bk.ret, *FIT8)
        st = summarise(ms, x)
        rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "resid_mom", "fit": list(FIT8), "grid_points": len(rows), "qualifying": len(good),
            "frozen": frozen, "grid": rows}  # fmt: skip


def passes46(st: dict[str, Any]) -> bool:
    return bool(st["mean_month"] > 0 and st["years_up"] * 2 > st["years"] and st["p_one_sided"] < ALPHA46)


def test46(rule: dict[str, Any], p: Panel, s: Signals) -> dict[str, Any]:
    q = {k: rule[k] for k in rule["params"]}
    chosen = picks46(p, s, q)
    hi = int(p.dates[-1])

    def run(panel: Panel, lo: int = TEST_START8, top: int = hi) -> tuple[dict[str, Any], r8.Book]:
        bk = book8(panel, chosen)
        ms, x, _ = beyond8(panel, bk.ret, lo, top, rule["beta"])
        return {**summarise(ms, x), "monthly": [[int(a), float(v)] for a, v in zip(ms, x, strict=True)]}, bk

    main, bk = run(p)
    _, raw = monthly(p.dates, bk.ret, TEST_START8, hi)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(p, cost_scale=2.0))[0],
        "2017_2021": run(p, TEST_START8, 20211231)[0],
        "2022_on": run(p, 20220101, hi)[0],
    }
    return {"idea": "resid_mom", "rule": q, "beta": rule["beta"], "test": [TEST_START8, hi], **main,
            "raw_ann_return": float(raw.mean() * 12) if len(raw) else None, "held": bk.held,
            "turnover": bk.turnover, "delisted": bk.delisted, "bar": ALPHA46, "passes": passes46(main),
            "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT46.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    if stage == "check":
        out = check46(p, s)
        save(OUT46 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT46 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        res = fit46(p, s)
        save(OUT46 / "resid_mom_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"n": fz["n"], "params": ["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                          "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT46 / "frozen.json", {"resid_mom": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["turnover"], 2), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years before costs, a description only
        p0 = replace(p, cost_scale=0.0)
        rows = []
        for q in GRID46:
            bk = book8(p0, picks46(p0, s, q))
            st = summarise(*beyond8(p0, bk.ret, *FIT8)[:2])
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"]})
        save(OUT46 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT46 / "frozen.json").read_text())["resid_mom"]
        if rule is None:
            print("nothing frozen")
            return
        res = test46(rule, p, s)
        save(OUT46 / "resid_mom_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
