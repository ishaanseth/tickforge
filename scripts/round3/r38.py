"""Round 38: long-term losers (docs/round38_plan.md), idea 102.

Round 8's machine (the 200 most traded NSE shares, the top N bought each month end against a short in Nifty, round
8's costs, fit 2009-2016, test from 2017) with one score: minus the share's return over months t-35 to t-12, from
round 17's monthly returns.

Usage: python r38.py check | fit | gross | test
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
from r17 import Months, months

OUT38 = ROOT / "results" / "round38"
N_TESTS38 = 102  # 101 tests in rounds 1 to 37 and the fund test, 1 idea here
ALPHA38 = 0.05 / N_TESTS38
SKIP = 12  # the latest months left out
SPAN = 24  # months in the formation window
MIN_VALID = 20
GRID38: list[Point] = grid(n=(20, 40))
CHECK_FROM = 201012


def long_losers(p: Panel, s: Signals, mo: Months, k: int) -> np.ndarray:
    """Minus the return over rows k - SKIP - SPAN + 1 to k - SKIP (row k is the month ending at month end k)."""
    lo, hi = k - SKIP - SPAN, k - SKIP  # month ends bounding the window
    if lo < 0:
        return np.full(len(p.isin), np.nan)
    valid = mo.ok[lo + 1 : hi + 1].sum(axis=0)
    ret = s.index[s.me[hi]] / s.index[s.me[lo]] - 1.0
    out: np.ndarray = np.where(valid >= MIN_VALID, -ret, np.nan)
    return out


def picks38(p: Panel, s: Signals, mo: Months, q: Point) -> dict[int, np.ndarray]:
    """Month end -> the N picks, only where at least 2N eligible stocks have a score."""
    n = int(q["n"])
    out = {}
    for k, t in enumerate(s.me):
        el = s.elig[int(t)]
        if not len(el):
            continue
        sc = long_losers(p, s, mo, k)
        if int(np.isfinite(sc[el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc, el, n)
    return out


def check38(p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    ym = p.dates[s.me] // 100
    step = np.diff((ym // 100) * 12 + ym % 100)
    consecutive = bool((step == 1).all())
    rows = [k for k in range(len(s.me)) if CHECK_FROM <= ym[k] <= FIT8[1] // 100 - 1]
    counts = [int(np.isfinite(long_losers(p, s, mo, k)[s.elig[int(s.me[k])]]).sum()) for k in rows]
    share = sum(1 for c in counts if c >= 80) / max(len(counts), 1)
    first = next((int(ym[k]) for k in range(len(s.me)) if np.isfinite(long_losers(p, s, mo, k)).any()), None)
    return {"month_ends": len(s.me), "consecutive_months": consecutive, "checked_month_ends": len(rows),
            "first_scored_month": first, "median_scored": float(np.median(counts)), "min_scored": min(counts),
            "share_80_or_more": share, "passes_plan_check": bool(consecutive and share >= 0.9)}  # fmt: skip


def fit38(p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    rows = []
    for q in GRID38:
        bk = book8(p, picks38(p, s, mo, q))
        ms, x, b = beyond8(p, bk.ret, *FIT8)
        st = summarise(ms, x)
        rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "long_losers", "fit": list(FIT8), "grid_points": len(rows), "qualifying": len(good),
            "frozen": frozen, "grid": rows}  # fmt: skip


def passes38(st: dict[str, Any]) -> bool:
    return bool(st["mean_month"] > 0 and st["years_up"] * 2 > st["years"] and st["p_one_sided"] < ALPHA38)


def test38(rule: dict[str, Any], p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    q = {k: rule[k] for k in rule["params"]}
    chosen = picks38(p, s, mo, q)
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
    return {"idea": "long_losers", "rule": q, "beta": rule["beta"], "test": [TEST_START8, hi], **main,
            "raw_ann_return": float(raw.mean() * 12) if len(raw) else None, "held": bk.held,
            "turnover": bk.turnover, "delisted": bk.delisted, "bar": ALPHA38, "passes": passes38(main),
            "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT38.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    mo = months(p, s)
    if stage == "check":
        out = check38(p, s, mo)
        save(OUT38 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT38 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        res = fit38(p, s, mo)
        save(OUT38 / "long_losers_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"n": fz["n"], "params": ["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                          "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT38 / "frozen.json", {"long_losers": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["turnover"], 2), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years before costs, a description only
        p0 = replace(p, cost_scale=0.0)
        rows = []
        for q in GRID38:
            bk = book8(p0, picks38(p0, s, mo, q))
            st = summarise(*beyond8(p0, bk.ret, *FIT8)[:2])
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"]})
        save(OUT38 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT38 / "frozen.json").read_text())["long_losers"]
        if rule is None:
            print("nothing frozen")
            return
        res = test38(rule, p, s, mo)
        save(OUT38 / "long_losers_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
