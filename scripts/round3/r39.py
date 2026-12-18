"""Round 39: long-term winners (docs/round39_plan.md), idea 103.

Round 38's machine with its score's sign flipped: buy the N of the 200 most traded NSE shares with the best return
over months t-35 to t-12, against a short in Nifty. Chosen after round 38's fit; the test years decide.

Usage: python r39.py check | fit | gross | test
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
from r38 import CHECK_FROM, long_losers

OUT39 = ROOT / "results" / "round39"
N_TESTS39 = 103  # 102 tests in rounds 1 to 38 and the fund test, 1 idea here
ALPHA39 = 0.05 / N_TESTS39
GRID39: list[Point] = grid(n=(20, 40))


def long_winners(p: Panel, s: Signals, mo: Months, k: int) -> np.ndarray:
    """The return over months t-35 to t-12: round 38's score with its sign flipped."""
    out: np.ndarray = -long_losers(p, s, mo, k)
    return out


def picks39(p: Panel, s: Signals, mo: Months, q: Point) -> dict[int, np.ndarray]:
    """Month end -> the N picks, only where at least 2N eligible stocks have a score."""
    n = int(q["n"])
    out = {}
    for k, t in enumerate(s.me):
        el = s.elig[int(t)]
        if not len(el):
            continue
        sc = long_winners(p, s, mo, k)
        if int(np.isfinite(sc[el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc, el, n)
    return out


def check39(p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    ym = p.dates[s.me] // 100
    step = np.diff((ym // 100) * 12 + ym % 100)
    consecutive = bool((step == 1).all())
    rows = [k for k in range(len(s.me)) if CHECK_FROM <= ym[k] <= FIT8[1] // 100 - 1]
    counts = [int(np.isfinite(long_winners(p, s, mo, k)[s.elig[int(s.me[k])]]).sum()) for k in rows]
    share = sum(1 for c in counts if c >= 80) / max(len(counts), 1)
    first = next((int(ym[k]) for k in range(len(s.me)) if np.isfinite(long_winners(p, s, mo, k)).any()), None)
    return {"month_ends": len(s.me), "consecutive_months": consecutive, "checked_month_ends": len(rows),
            "first_scored_month": first, "median_scored": float(np.median(counts)), "min_scored": min(counts),
            "share_80_or_more": share, "passes_plan_check": bool(consecutive and share >= 0.9)}  # fmt: skip


def fit39(p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    rows = []
    for q in GRID39:
        bk = book8(p, picks39(p, s, mo, q))
        ms, x, b = beyond8(p, bk.ret, *FIT8)
        st = summarise(ms, x)
        rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "long_winners", "fit": list(FIT8), "grid_points": len(rows), "qualifying": len(good),
            "frozen": frozen, "grid": rows}  # fmt: skip


def passes39(st: dict[str, Any]) -> bool:
    return bool(st["mean_month"] > 0 and st["years_up"] * 2 > st["years"] and st["p_one_sided"] < ALPHA39)


def test39(rule: dict[str, Any], p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    q = {k: rule[k] for k in rule["params"]}
    chosen = picks39(p, s, mo, q)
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
    return {"idea": "long_winners", "rule": q, "beta": rule["beta"], "test": [TEST_START8, hi], **main,
            "raw_ann_return": float(raw.mean() * 12) if len(raw) else None, "held": bk.held,
            "turnover": bk.turnover, "delisted": bk.delisted, "bar": ALPHA39, "passes": passes39(main),
            "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT39.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    mo = months(p, s)
    if stage == "check":
        out = check39(p, s, mo)
        save(OUT39 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT39 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        res = fit39(p, s, mo)
        save(OUT39 / "long_winners_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"n": fz["n"], "params": ["n"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                          "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT39 / "frozen.json", {"long_winners": frozen})
        for r in res["grid"]:
            print(r["n"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["turnover"], 2), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # the fit years before costs, a description only
        p0 = replace(p, cost_scale=0.0)
        rows = []
        for q in GRID39:
            bk = book8(p0, picks39(p0, s, mo, q))
            st = summarise(*beyond8(p0, bk.ret, *FIT8)[:2])
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"]})
        save(OUT39 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT39 / "frozen.json").read_text())["long_winners"]
        if rule is None:
            print("nothing frozen")
            return
        res = test39(rule, p, s, mo)
        save(OUT39 / "long_winners_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
