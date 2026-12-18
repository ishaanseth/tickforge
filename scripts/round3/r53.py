"""Round 53: rotating among the futures signals (docs/round53_plan.md), idea 117.

Five signals on round 10's book of stock futures, N = 20 a side: betting against beta, lottery stocks, residual
momentum, residual reversal and plain momentum. Each period, hold the average of those whose net returns over the
previous L periods summed above zero. Judged with no market adjustment.

Usage: python r53.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r10
import r15
import r35
import r47
import r49
import r52
from r3common import ROOT, save, summarise
from r9 import DATA9
from r10 import FIT10, Ctx10, Idea10, Moves, Period10, grid

OUT53 = ROOT / "results" / "round53"
N_TESTS53 = 117  # 116 tests in rounds 1 to 52 and the fund test, 1 idea here
ALPHA53 = 0.05 / N_TESTS53
N53 = 20
LOOKBACKS = (6, 12)
MIN_TRADED = 0.75
TEST53 = (202101, 202611)
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
SIGNALS = ("against_beta", "lottery", "resid_mom", "resid_rev", "momentum")


def rotate(r: np.ndarray, lookback: int) -> tuple[np.ndarray, np.ndarray]:
    """r is periods by signals. For each period from `lookback` on: the average of the signals whose previous
    `lookback` returns sum above zero (zero if none), and which were held."""
    out, held = [], []
    for k in range(lookback, r.shape[0]):
        on = r[k - lookback : k].sum(axis=0) > 0
        out.append(float(r[k, on].mean()) if on.any() else 0.0)
        held.append(on)
    return np.array(out), np.array(held, dtype=bool).reshape(-1, r.shape[1])


def signals(c: Ctx10, ps: list[Period10]) -> dict[str, Idea10]:
    import r8

    panel = r8.load()
    need: dict[int, set[str]] = {}
    for p in ps:
        need.setdefault(int(c.days[p.signal]), set()).update(c.fut[p.signal])
    cols = r35.columns(panel, need, DATA9 / "cols53.pkl")
    one = grid(n=(N53,))
    return {
        "against_beta": Idea10(lambda h, s, q: r15.beta(h, s, {"window": 60}), one),
        "lottery": Idea10(r15.lottery, one),
        "resid_mom": replace(r47.make_idea(panel, cols), grid=one),
        "resid_rev": replace(r49.make_idea(panel, cols), grid=one),
        "momentum": Idea10(r52.momentum, one),
    }


def table(c: Ctx10, ps: list[Period10], moves: Moves, ideas: dict[str, Idea10], scale: float = 1.0) -> Any:
    """(months, periods by signals net returns, traded mask, market) over every period."""
    cc = replace(c, cost_scale=scale)
    runs = [r10.run10(cc, ps, moves, ideas[s], {"n": N53}) for s in SIGNALS]
    months = runs[0].months
    r = np.column_stack([x.net for x in runs])
    traded = np.column_stack([(x.long != 0) | (x.short != 0) for x in runs])
    return months, r, traded, runs[0].mkt


def window(months: np.ndarray, x: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    keep = (months >= lo) & (months <= hi)
    return months[keep], x[keep]


def main(stage: str) -> None:
    OUT53.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    ideas = signals(c, ps)
    months, r, traded, mkt = table(c, ps, moves, ideas)
    fit = (months >= FIT10[0]) & (months <= FIT10[1])
    if stage == "check":
        share = traded[fit].mean(axis=0)
        out = {
            s: {"traded_share": float(share[k]), "kept": bool(share[k] >= MIN_TRADED)} for k, s in enumerate(SIGNALS)
        }
        save(OUT53 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    check = json.loads((OUT53 / "data_check.json").read_text())
    kept = [k for k, s in enumerate(SIGNALS) if check[s]["kept"]]
    r, traded = r[:, kept], traded[:, kept]
    if stage in ("fit", "gross"):
        if stage == "gross":  # the fit years with no costs, a description only
            r = table(c, ps, moves, ideas, scale=0.0)[1][:, kept]
        rows = []
        for lb in LOOKBACKS:
            x, held = rotate(r, lb)
            m, v = window(months[lb:], x, *FIT10)
            s = summarise(m, v)
            ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({"lookback": lb, **s, "held_share": float(held.mean()), "qualifies": ok})
        if stage == "gross":
            save(OUT53 / "gross.json", [{"lookback": w["lookback"], "ann_return_before_costs": w["ann_return"],
                                         "t_nw": w["t_nw"]} for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen = None if best is None else {k: best[k] for k in ("lookback", "sharpe", "t_nw", "ann_return")}
            save(OUT53 / "fit.json", {"signals": [SIGNALS[k] for k in kept], "grid": rows})
            save(OUT53 / "frozen.json", {"rotation": frozen})
            print("frozen", frozen)
        for row in rows:
            print(row["lookback"], round(row["ann_return"], 4), round(row["t_nw"], 2), row["years_up"], row["years"])
    elif stage == "test":
        rule = json.loads((OUT53 / "frozen.json").read_text())["rotation"]
        if rule is None:
            raise SystemExit("nothing frozen")
        lb = int(rule["lookback"])
        x, held = rotate(r, lb)
        m, v = window(months[lb:], x, *TEST53)
        s = summarise(m, v)
        x2, _ = rotate(table(c, ps, moves, ideas, scale=2.0)[1][:, kept], lb)
        checks: dict[str, Any] = {"double_costs": {k: summarise(*window(months[lb:], x2, *TEST53))[k] for k in KEEP}}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: summarise(*window(m, v, lo, hi))[k] for k in KEEP}
        mk = window(months[lb:], mkt[lb:], *TEST53)[1]
        checks["beta"] = float(np.cov(v, mk)[0, 1] / np.var(mk, ddof=1))
        in_test = (months[lb:] >= TEST53[0]) & (months[lb:] <= TEST53[1])
        checks["held_share"] = {SIGNALS[k]: float(held[in_test, j].mean()) for j, k in enumerate(kept)}
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA53)
        res = {"rule": rule, **s, "bar": ALPHA53, "passes": passes, "checks": checks,
               "monthly": [[int(a), float(b)] for a, b in zip(m, v, strict=True)]}  # fmt: skip
        save(OUT53 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
