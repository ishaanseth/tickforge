"""Round 122: timing the Nifty from who holds index options (docs/round122_plan.md), ideas 211 and 212.

211 FIIs' bullish share of index options against its trailing median, 212 clients' read the other way. A
participant's bullish share is (calls long + puts short) over all four index option columns. Readings from day t's
participant file set the Nifty near-future position from the close of t+1 (rule 1), as in round 79.

Usage: python r122.py check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import sys
from itertools import product
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise
from r9 import DATA9

r77.CACHE77 = DATA9 / "idx122.pkl"  # round 77's cache from 2010 is no longer on disk; this one starts in May 2016

DATA122 = ROOT / "data" / "nseoi"
OUT122 = ROOT / "results" / "round122"
N_TESTS122 = 212  # 210 tests to round 121, 2 ideas here
ALPHA122 = 0.05 / N_TESTS122
FIRST122 = 20160501
FIT122 = (201610, 202012)
TEST122 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
COLS = ("Option Index Call Long", "Option Index Put Long", "Option Index Call Short", "Option Index Put Short")
SETTINGS = [{"lookback": lb, "hold": h} for lb, h in product((20, 60), (1, 5))]
GRIDS: dict[str, list[dict[str, Any]]] = {"fii_options": SETTINGS, "client_contra": SETTINGS}


def parse122(text: str) -> dict[str, tuple[float, float, float, float]]:
    """Participant -> (index calls long, puts long, calls short, puts short) in contracts."""
    lines = [x for x in text.splitlines() if x.strip()]
    head = next((i for i, x in enumerate(lines) if "Option Index Call Long" in x), None)
    if head is None:
        return {}
    rows = csv.reader(io.StringIO("\n".join(lines[head:])))
    cols = [c.strip() for c in next(rows)]
    idx = [cols.index(c) for c in COLS]
    out = {}
    for r in rows:
        if len(r) <= max(idx):
            continue
        try:
            v = tuple(float(r[i]) for i in idx)
        except ValueError:
            continue
        out[r[0].strip().upper()] = (v[0], v[1], v[2], v[3])
    return out


def bullish(v: tuple[float, float, float, float]) -> float:
    cl, pl, cs, ps = v
    tot = cl + pl + cs + ps
    return (cl + ps) / tot if tot > 0 else float("nan")


def shares(days: np.ndarray) -> dict[str, np.ndarray]:
    """Each day's bullish share of index options for FIIs and clients (NaN without a file)."""
    out = {w: np.full(len(days), np.nan) for w in ("FII", "CLIENT")}
    for i, d in enumerate(days.tolist()):
        path = DATA122 / f"{d}.csv"
        if not path.exists():
            continue
        p = parse122(path.read_text(errors="replace"))
        for w in out:
            if w in p:
                out[w][i] = bullish(p[w])
    return out


def signal(idea: str, cfg: dict[str, Any], sh: dict[str, np.ndarray]) -> tuple[np.ndarray, int]:
    x = sh["FII"] if idea == "fii_options" else sh["CLIENT"]
    med = r77.trailing_median(x, int(cfg["lookback"]))
    s = np.sign(x - med)
    s[~(np.isfinite(x) & np.isfinite(med))] = np.nan
    if idea == "client_contra":
        s = -s
    return s, int(cfg["hold"])


Result = tuple[np.ndarray, np.ndarray, np.ndarray, float, float]


def run(leg: r77.Leg, sh: dict[str, np.ndarray], idea: str, cfg: dict[str, Any], lo: int, hi: int,
        scale: float = 1.0, beta: float | None = None) -> Result:  # fmt: skip
    """(months, beyond the market, raw, beta, share of months skipped), as round 79's run."""
    sig, hold = signal(idea, cfg, sh)
    first = int(np.argmax(leg.days >= FIRST122))
    sig[:first] = np.nan
    pos = r77.positions(sig, hold)
    net = r77.daily_net(leg, pos, scale)
    if beta is None:
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT122), r77.market_monthly(leg, *FIT122)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, net, lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    raw = np.array([r[k] for k in ks])
    beyond = np.array([r[k] - beta * m[k] for k in ks])
    reading = np.zeros(len(sig), dtype=bool)
    reading[first::hold] = True
    return np.array(ks, dtype=np.int64), beyond, raw, beta, r77.skipped(leg, sig, lo, hi, reading)


def main(stage: str) -> None:
    OUT122.mkdir(parents=True, exist_ok=True)
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    sh = shares(leg.days)
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT122[0]) & (mo <= FIT122[1])
        ok = np.isfinite(sh["FII"][k]) & np.isfinite(sh["CLIENT"][k]) & np.isfinite(leg.ret[k])
        dc = {"fit_days": int(k.sum()), "with_files": int(ok.sum()), "share": float(ok.mean()),
              "first_leg_day": int(leg.days[0]), "passes_plan_check": bool(ok.mean() >= MIN_DAYS)}  # fmt: skip
        save(OUT122 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT122 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        fit_out: dict[str, Any] = {}
        frozen: dict[str, Any] = {}
        for idea, grid in GRIDS.items():
            rows = []
            for cfg in grid:
                m, x, _, beta, skip = run(leg, sh, idea, cfg, *FIT122, scale=scale)
                s = summarise(m, x)
                qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
                rows.append({**cfg, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                             "monthly": r77.pairs(m, x)})  # fmt: skip
                print(idea, cfg, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                      round(skip, 3), round(beta, 3))  # fmt: skip
            fit_out[idea] = rows
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen[idea] = None if best is None else {**{k: best[k] for k in grid[0]}, "beta": best["beta"],
                                                      "sharpe": best["sharpe"], "t_nw": best["t_nw"],
                                                      "ann_return": best["ann_return"]}  # fmt: skip
        if stage == "gross":
            save(OUT122 / "gross.json", {i: [{**{k: w[k] for k in GRIDS[i][0]},
                                              "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                             for w in rows] for i, rows in fit_out.items()})  # fmt: skip
        else:
            save(OUT122 / "fit.json", fit_out)
            save(OUT122 / "frozen.json", frozen)
            print("frozen", json.dumps(frozen))
    elif stage == "test":
        frozen = json.loads((OUT122 / "frozen.json").read_text())
        res: dict[str, Any] = {}
        for idea, rule in frozen.items():
            if rule is None:
                res[idea] = None
                continue
            cfg = {k: rule[k] for k in GRIDS[idea][0]}
            m, x, raw, _, _ = run(leg, sh, idea, cfg, *TEST122, beta=rule["beta"])
            _, x15, _, _, _ = run(leg, sh, idea, cfg, *TEST122, scale=1.5, beta=rule["beta"])
            v = judge(m, x, x15, ALPHA122)
            res[idea] = {"rule": rule, **v, "before_beta": summarise(m, raw)["ann_return"],
                         "monthly": r77.pairs(m, x)}  # fmt: skip
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        save(OUT122 / "test.json", res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
