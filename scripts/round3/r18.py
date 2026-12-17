"""Round 18: an unusual burst of trading (docs/round18_plan.md).

Round 8's machine with two scores from each share's own rupees traded: Gervais, Kaniel and Mingelgrin's
volume shock (buy the highest), and my shares nobody is trading (buy the lowest).

Usage: python r18.py check | fit | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r8
from r3common import ROOT, Point, monthly, qualifies, save, summarise
from r8 import FIT8, TEST_START8, Idea8, Panel, Signals, beyond8, book8, grid, pick

OUT18 = ROOT / "results" / "round18"
N_TESTS18 = 82  # 80 tests in rounds 1 to 17 and the fund test, 2 ideas here
ALPHA18 = 0.05 / N_TESTS18
BASE_DAYS = 120
PRICED = 0.8


def ratio(p: Panel, s: Signals, t: int, w: int) -> np.ndarray:
    """Average rupees traded over the last w days over the average in the BASE_DAYS before them, less 1."""
    lo = t + 1 - w - BASE_DAYS
    if lo < 0:
        return np.full(len(p.isin), np.nan)
    v = p.value.astype(np.float64)
    recent, base = v[t + 1 - w : t + 1].mean(axis=0), v[lo : t + 1 - w].mean(axis=0)
    ok = (r8.count(s, t, w) >= PRICED * w) & (r8.count(s, t - w, BASE_DAYS) >= PRICED * BASE_DAYS) & (base > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        out: np.ndarray = np.where(ok, recent / base - 1.0, np.nan)
    return out


def volume_shock(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    return ratio(p, s, t, int(q["window"]))


def neglected(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    out: np.ndarray = -ratio(p, s, t, 20)
    return out


IDEAS18: dict[str, Idea8] = {
    "volume_shock": Idea8(volume_shock, grid(window=(5, 20), n=(20, 40))),
    "neglected": Idea8(neglected, grid(n=(20, 40))),
}
LABELS18 = {"volume_shock": "81. Volume shock", "neglected": "82. Shares nobody is trading (mine)"}


def picks18(p: Panel, s: Signals, idea: Idea8, q: Point) -> dict[int, np.ndarray]:
    """Month end -> the N picks, only where at least 2N eligible shares have a score."""
    n = int(q["n"])
    out = {}
    for t in s.me:
        el = s.elig[int(t)]
        if not len(el):
            continue
        sc = idea.score(p, s, int(t), q)
        if int(np.isfinite(sc[el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc, el, n)
    return out


def check18(p: Panel, s: Signals) -> dict[str, Any]:
    ends = [int(t) for t in s.me if FIT8[0] <= p.dates[t] <= FIT8[1]]
    out: dict[str, Any] = {"checked_month_ends": len(ends)}
    ok = True
    for name, idea in IDEAS18.items():
        q = max(idea.grid, key=lambda x: (int(x.get("window", 0)), int(x["n"])))
        counts = [int(np.isfinite(idea.score(p, s, t, q)[s.elig[t]]).sum()) for t in ends]
        share = sum(1 for c in counts if c >= 80) / max(len(counts), 1)
        out[name] = {"median_scored": float(np.median(counts)), "min_scored": min(counts),
                     "share_80_or_more": share}  # fmt: skip
        ok &= share >= 0.9
    out["passes_plan_check"] = bool(ok)
    return out


def fit18(name: str, p: Panel, s: Signals) -> dict[str, Any]:
    idea = IDEAS18[name]
    rows = []
    for q in idea.grid:
        bk = book8(p, picks18(p, s, idea, q))
        ms, x, b = beyond8(p, bk.ret, *FIT8)
        st = summarise(ms, x)
        p0 = replace(p, cost_scale=0.0)
        before = summarise(*beyond8(p0, book8(p0, picks18(p0, s, idea, q)).ret, *FIT8)[:2])
        rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st),
                     "before_costs": before["ann_return"]})  # fmt: skip
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": name, "fit": list(FIT8), "grid_points": len(rows), "qualifying": len(good), "frozen": frozen,
            "grid": rows}  # fmt: skip


def passes18(st: dict[str, Any]) -> bool:
    return bool(st["mean_month"] > 0 and st["years_up"] * 2 > st["years"] and st["p_one_sided"] < ALPHA18)


def test18(name: str, rule: dict[str, Any], p: Panel, s: Signals) -> dict[str, Any]:
    q = {k: rule[k] for k in rule["params"]}
    chosen = picks18(p, s, IDEAS18[name], q)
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
            "turnover": bk.turnover, "delisted": bk.delisted, "bar": ALPHA18, "passes": passes18(main),
            "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT18.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    if stage == "check":
        out = check18(p, s)
        save(OUT18 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        frozen: dict[str, Any] = {}
        for name, idea in IDEAS18.items():
            res = fit18(name, p, s)
            save(OUT18 / f"{name}_fit.json", res)
            fz = res["frozen"]
            if fz is not None:
                params = list(idea.grid[0])
                frozen[name] = {**{k: fz[k] for k in params}, "params": params, "beta": fz["beta"],
                                "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen.get(name))
            for r in res["grid"]:
                print("  ", {k: r[k] for k in idea.grid[0]}, round(r["ann_return"], 4), round(r["t_nw"], 2),
                      r["years_up"], r["years"], "before costs", round(r["before_costs"], 4))  # fmt: skip
        save(OUT18 / "frozen.json", frozen)
    elif stage == "test":
        for name, rule in json.loads((OUT18 / "frozen.json").read_text()).items():
            res = test18(name, rule, p, s)
            save(OUT18 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
            print(json.dumps(res["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
