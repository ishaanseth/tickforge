"""Round 17: the same calendar month, a year or more ago (docs/round17_plan.md).

Round 8's machine (the 200 most traded NSE shares, the top N bought each month end against a short in
Nifty, round 8's costs, fit 2009-2016, test from 2017) with two scores from each share's own past returns
in the coming calendar month: Heston and Sadka's same-month average and my same-month less other-months.

Usage: python r17.py check | fit | diag | test
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import r8
from r3common import ROOT, Point, monthly, qualifies, save, summarise
from r8 import FIT8, TEST_START8, Panel, Signals, beyond8, book8, grid, pick

OUT17 = ROOT / "results" / "round17"
N_TESTS17 = 80  # 78 tests in rounds 1 to 16 and the fund test, 2 ideas here
ALPHA17 = 0.05 / N_TESTS17
VALID_SHARE = 0.8  # a month counts for a stock with a close on this share of its trading days
SPREAD_YEARS = 5
SPREAD_SAME = 3
SPREAD_OTHER = 0.8
DROPPED17 = {"seasonal_spread"}  # failed the data check (plan, amendment 1); still counted
CHECK_FROM = 201012  # first month end that can have three years of history behind the coming month


@dataclass
class Months:
    """Each stock's return in each month (row k: month end k-1 to k), and whether that month is valid."""

    ret: np.ndarray  # (month end, stock)
    ok: np.ndarray  # (month end, stock) bool; row 0 is never valid


def months(p: Panel, s: Signals) -> Months:
    me = s.me
    m = len(me)
    ret = np.full((m, len(p.isin)), np.nan)
    ok = np.zeros((m, len(p.isin)), bool)
    have = np.concatenate([[0], np.cumsum(p.have)])
    for k in range(1, m):
        a, b = int(me[k - 1]), int(me[k])
        days = int(have[b + 1] - have[a + 1])
        priced = s.nprice[b + 1] - s.nprice[a + 1]
        ret[k] = s.index[b] / s.index[a] - 1.0
        ok[k] = priced >= VALID_SHARE * max(days, 1)
    return Months(ret, ok)


def same_rows(k: int, years: int) -> list[int]:
    """Rows holding the coming month (row k + 1) in each of the last `years` years."""
    return [k + 1 - 12 * y for y in range(1, years + 1) if k + 1 - 12 * y >= 1]


def _mean_valid(mo: Months, rows: list[int]) -> tuple[np.ndarray, np.ndarray]:
    n = len(mo.ok[0])
    if not rows:
        return np.full(n, np.nan), np.zeros(n, np.int64)
    r, ok = mo.ret[rows], mo.ok[rows]
    cnt = ok.sum(axis=0)
    tot = np.where(ok, r, 0.0).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return tot / cnt, cnt


def same_month(mo: Months, k: int, q: Point) -> np.ndarray:
    years = int(q["back"])
    need = 1 if years == 1 else 3
    avg, cnt = _mean_valid(mo, same_rows(k, years))
    out: np.ndarray = np.where(cnt >= need, avg, np.nan)
    return out


def seasonal_spread(mo: Months, k: int, q: Point) -> np.ndarray:
    same = same_rows(k, SPREAD_YEARS)
    other = [r for r in range(k + 1 - 12 * SPREAD_YEARS, k + 1) if r >= 1 and r not in same]
    a, ca = _mean_valid(mo, same)
    b, cb = _mean_valid(mo, other)
    n_other = 12 * SPREAD_YEARS - SPREAD_YEARS
    ok = (ca >= SPREAD_SAME) & (cb >= SPREAD_OTHER * n_other)
    out: np.ndarray = np.where(ok, a - b, np.nan)
    return out


Score17 = Callable[[Months, int, Point], np.ndarray]


@dataclass
class Idea17:
    score: Score17
    grid: list[Point]


IDEAS17: dict[str, Idea17] = {
    "same_month": Idea17(same_month, grid(back=(1, 5), n=(20, 40))),
    "seasonal_spread": Idea17(seasonal_spread, grid(n=(20, 40))),
}
LABELS17 = {
    "same_month": "79. Same month (Heston and Sadka)",
    "seasonal_spread": "80. Same month less other months (mine)",
}


def picks17(p: Panel, s: Signals, mo: Months, idea: Idea17, q: Point) -> dict[int, np.ndarray]:
    """Month end -> the N picks, only where at least 2N eligible stocks have a score."""
    n = int(q["n"])
    out = {}
    for k, t in enumerate(s.me):
        el = s.elig[int(t)]
        if not len(el):
            continue
        sc = idea.score(mo, k, q)
        if int(np.isfinite(sc[el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc, el, n)
    return out


def check17(p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    ym = p.dates[s.me] // 100
    step = np.diff((ym // 100) * 12 + ym % 100)
    consecutive = bool((step == 1).all())
    lo, hi = CHECK_FROM, FIT8[1] // 100 - 1
    rows = [k for k, t in enumerate(s.me) if lo <= ym[k] <= hi]
    out: dict[str, Any] = {"month_ends": len(s.me), "consecutive_months": consecutive, "checked_month_ends": len(rows)}
    ok = consecutive
    for name, idea in IDEAS17.items():
        for q in idea.grid:
            if int(q["n"]) != 40:
                continue
            counts = [int(np.isfinite(idea.score(mo, k, q)[s.elig[int(s.me[k])]]).sum()) for k in rows]
            share = sum(1 for c in counts if c >= 80) / max(len(counts), 1)
            label = name + "".join(f" {a}={b}" for a, b in q.items() if a != "n")
            out[label] = {"median_scored": float(np.median(counts)), "min_scored": min(counts),
                          "share_80_or_more": share}  # fmt: skip
            ok &= share >= 0.9
    out["passes_plan_check"] = bool(ok)
    return out


def fit17(name: str, p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    idea = IDEAS17[name]
    rows = []
    for q in idea.grid:
        bk = book8(p, picks17(p, s, mo, idea, q))
        ms, x, b = beyond8(p, bk.ret, *FIT8)
        st = summarise(ms, x)
        rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": name, "fit": list(FIT8), "grid_points": len(rows), "qualifying": len(good), "frozen": frozen,
            "grid": rows}  # fmt: skip


def passes17(st: dict[str, Any]) -> bool:
    return bool(st["mean_month"] > 0 and st["years_up"] * 2 > st["years"] and st["p_one_sided"] < ALPHA17)


def test17(name: str, rule: dict[str, Any], p: Panel, s: Signals, mo: Months) -> dict[str, Any]:
    q = {k: rule[k] for k in rule["params"]}
    chosen = picks17(p, s, mo, IDEAS17[name], q)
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
    return {"idea": name, "rule": q, "beta": rule["beta"], "test": [TEST_START8, hi], **main,
            "raw_ann_return": float(raw.mean() * 12) if len(raw) else None, "held": bk.held,
            "turnover": bk.turnover, "delisted": bk.delisted, "bar": ALPHA17, "passes": passes17(main),
            "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT17.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    mo = months(p, s)
    if stage == "check":
        out = check17(p, s, mo)
        save(OUT17 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        frozen: dict[str, Any] = {}
        for name, idea in IDEAS17.items():
            if name in DROPPED17:
                continue
            res = fit17(name, p, s, mo)
            save(OUT17 / f"{name}_fit.json", res)
            fz = res["frozen"]
            if fz is not None:
                params = list(idea.grid[0])
                frozen[name] = {**{k: fz[k] for k in params}, "params": params, "beta": fz["beta"],
                                "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen.get(name))
            for r in res["grid"]:
                print("  ", {k: r[k] for k in idea.grid[0]}, round(r["ann_return"], 4), round(r["t_nw"], 2),
                      r["years_up"], r["years"])  # fmt: skip
        save(OUT17 / "frozen.json", frozen)
    elif stage == "diag":  # the fit years before costs, a description only
        p0 = replace(p, cost_scale=0.0)
        rows: list[dict[str, Any]] = []
        for q in IDEAS17["same_month"].grid:
            bk = book8(p0, picks17(p0, s, mo, IDEAS17["same_month"], q))
            st = summarise(*beyond8(p0, bk.ret, *FIT8)[:2])
            rows.append({**q, "ann_return_before_costs": st["ann_return"], "t_nw": st["t_nw"]})
        save(OUT17 / "before_costs.json", rows)
        print(json.dumps(rows, indent=1))
    elif stage == "test":
        for name, rule in json.loads((OUT17 / "frozen.json").read_text()).items():
            res = test17(name, rule, p, s, mo)
            save(OUT17 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
            print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
