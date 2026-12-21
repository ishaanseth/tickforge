"""Round 162: buying the biggest falls on heavy trading (docs/round162_plan.md), idea 252.

Round 161's score reversed on round 8's book: the shares that fell most against the Nifty around their heaviest
trading day of the last 63 days are bought, fitted on 2010 to 2020 and tested once on January 2021 to November 2026.

Usage: python r162.py fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

import numpy as np
import r8
import r161
from pit import judge
from r3common import ROOT, Point, qualifies, save, summarise
from r8 import Panel, Signals, beyond8, book8, grid, pick

OUT162 = ROOT / "results" / "round162"
N_TESTS162 = 252  # 251 tests to round 161, 1 idea here
ALPHA162 = 0.05 / N_TESTS162
FIT162 = (20100101, 20201231)
TEST162 = (20210101, 20261130)
GRID162: list[Point] = grid(n=(20, 40))


def scores(p: Panel, s: Signals, t: int) -> np.ndarray:
    """Minus round 161's event score at month end t."""
    return -r161.scores(p, s, t)


def all_scores(p: Panel, s: Signals) -> dict[int, np.ndarray]:
    return {int(t): scores(p, s, int(t)) for t in s.me}


def picks162(s: Signals, sc: dict[int, np.ndarray], n: int) -> dict[int, np.ndarray]:
    out = {}
    for t in s.me:
        el = s.elig[int(t)]
        if len(el) and int(np.isfinite(sc[int(t)][el]).sum()) >= 2 * n:
            out[int(t)] = pick(sc[int(t)], el, n)
    return out


def main(stage: str) -> None:
    OUT162.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    sc = all_scores(p, s)
    if not json.loads((r161.OUT161 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("round 161's data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        panel = replace(p, cost_scale=0.0) if stage == "gross" else p
        rows: list[dict[str, Any]] = []
        for q in GRID162:
            bk = book8(panel, picks162(s, sc, int(q["n"])))
            ms, x, b = beyond8(panel, bk.ret, *FIT162)
            st = summarise(ms, x)
            rows.append({**q, **st, "beta": b, "held": bk.held, "turnover": bk.turnover, "qualifies": qualifies(st),
                         "monthly": [[int(a), float(v)] for a, v in zip(ms, x, strict=True)]})  # fmt: skip
            print(stage, q, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"],
                  round(b, 3), round(bk.turnover, 2))  # fmt: skip
        if stage == "gross":
            save(OUT162 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT162 / "fit.json", {"grid": rows})
        save(OUT162 / "frozen.json", {"event_reversal": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT162 / "frozen.json").read_text())["event_reversal"]
        if rule is None:
            raise SystemExit("nothing frozen")
        chosen = picks162(s, sc, int(rule["n"]))
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            bk = book8(replace(p, cost_scale=scale), chosen)
            ms, xs[scale], _ = beyond8(p, bk.ret, *TEST162, beta)
        out: dict[str, Any] = {"rule": {"n": rule["n"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA162),
                               "double_costs": summarise(ms, xs[2.0]),
                               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0], strict=True)]}  # fmt: skip
        save(OUT162 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
