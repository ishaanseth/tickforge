"""Round 32: sell hedged straddles where the option volatility curve is most inverted (idea 96).

Uses round 12's data, periods, universe, straddles, hedge, costs, fit and test exactly
(docs/round32_plan.md). New: each signal day's options of the expiry after the period expiry, to
measure each stock's slope (far at-the-money implied volatility less near).

Usage: python r32.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import pickle
import sys
from typing import Any

import numpy as np
import r10
import r12
from r3common import ROOT, Point, save
from r9 import DATA9, file_for
from r10 import FIT10, NEAR_DAYS, Ctx10, Period10, contract, price
from r12 import Costs, Idea12, Row, Run12, grid

OUT32 = ROOT / "results" / "round32"
CACHE32 = DATA9 / "far32.pkl"
N_TESTS32 = 96  # 95 tests in rounds 1 to 31 and the fund test, 1 here
ALPHA32 = 0.05 / N_TESTS32
MIN_MULT = 4
CHECK_MIN = 40  # ranked stocks with a straddle that K = 10 needs (4K)
MAX_BAD = 0.10

Far = dict[int, tuple[int, dict[str, np.ndarray]]]  # period month -> (far expiry, symbol -> options)


def far_expiry(fut_day: dict[str, np.ndarray], near: int) -> int | None:
    """The first futures expiry listed on the day that is more than NEAR_DAYS calendar days after `near`."""
    lim = r10._days(np.array([float(near)]))[0] + NEAR_DAYS
    exps = {int(e) for rows in fut_day.values() if len(rows) for e in rows[:, 0]}
    later = sorted(e for e in exps if r10._days(np.array([float(e)]))[0] > lim)
    return later[0] if later else None


def atm_mean_iv(opts: np.ndarray, f: float, t: float) -> float:
    """Mean of the call's and the put's implied volatility at the strike nearest f where both traded.

    `opts` has round 12's columns (strike, call, close, settle, traded, oi)."""
    if not math.isfinite(f) or t <= 0 or not len(opts):
        return math.nan
    iv = r10.valid_ivs(opts[:, [0, 1, 2, 4, 5]], f, t)
    strikes = sorted({k for k, call in iv if (k, not call) in iv}, key=lambda k: (abs(k - f), k))
    return 0.5 * (iv[(strikes[0], True)] + iv[(strikes[0], False)]) if strikes else math.nan


def load_far(c: Ctx10, ps: list[Period10]) -> Far:
    if CACHE32.exists():
        out: Far = pickle.loads(CACHE32.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return out
    far: Far = {}
    for p in ps:
        fexp = far_expiry(c.fut[p.signal], p.expiry)
        d = int(c.days[p.signal])
        path = file_for(d)
        if fexp is None or path is None:
            continue
        far[p.month] = (fexp, r12.read12(path, d, fexp))
        print(f"read far {p.month}", file=sys.stderr)
    CACHE32.write_bytes(pickle.dumps(far))
    return far


def far_iv(c: Ctx10, far: Far, sym: str, p: Period10) -> float:
    got = far.get(p.month)
    if got is None:
        return math.nan
    fexp, opts = got
    o = opts.get(sym)
    if o is None:
        return math.nan
    f = price(contract(c.fut[p.signal].get(sym), fexp))
    days = r10._days(np.array([float(fexp)]))[0] - r10._days(np.array([float(c.days[p.signal])]))[0]
    return atm_mean_iv(o, f, float(days) / 365.0)


def slopes(c: Ctx10, far: Far, p: Period10) -> dict[str, float]:
    out = {}
    for s in r12.universe(c, p):
        v = far_iv(c, far, s, p) - r12.atm_iv(c, s, p)
        if math.isfinite(v):
            out[s] = v
    return out


def lowest(sl: dict[str, float], k: int) -> list[str] | None:
    """The k stocks with the lowest slope, or None with fewer than MIN_MULT * k ranked."""
    if len(sl) < MIN_MULT * k:
        return None
    return [s for _, s in sorted((v, s) for s, v in sl.items())[:k]]


def make_idea(far: Far) -> Idea12:
    def inverted(r: Run12, p: Period10, q: Point) -> Row | None:
        k = int(q["k"])
        chosen = lowest(slopes(r.c, far, p), k)
        return None if chosen is None else r12._short_book(r, p, chosen, k)

    return Idea12(inverted, grid(k=(10, 20)))


def check32(run: Run12, far: Far, ps: list[Period10]) -> dict[str, Any]:
    fps = r12.window(ps, *FIT10)
    ranked, both, med = [], [], []
    for p in fps:
        sl = slopes(run.c, far, p)
        ranked.append(len(sl))
        both.append(sum(1 for s in sl if run.trade(s, p, True) is not None))
        if sl:
            med.append(float(np.median(list(sl.values()))))
    bad = sum(1 for n in both if n < CHECK_MIN) / max(len(both), 1)
    years: dict[int, list[int]] = {}
    for p in ps:  # availability only, every period: how many stocks could be ranked and held
        sl = slopes(run.c, far, p)
        years.setdefault(p.month // 100, []).append(sum(1 for s in sl if run.trade(s, p, True) is not None))
    return {
        "fit_periods": len(fps),
        "periods_with_far_options": sum(1 for p in fps if p.month in far),
        "ranked_median": float(np.median(ranked)),
        "ranked_min": int(min(ranked)),
        "ranked_with_straddle_median": float(np.median(both)),
        "ranked_with_straddle_min": int(min(both)),
        "periods_below_40": bad,
        "median_slope_median": float(np.median(med)) if med else math.nan,
        "share_of_periods_with_negative_median_slope": float(np.mean([m < 0 for m in med])) if med else math.nan,
        "passes_plan_check": bool(bad <= MAX_BAD),
        "ranked_with_straddle_by_year": {str(y): {"median": float(np.median(v)), "min": int(min(v))}
                                         for y, v in sorted(years.items())},
    }  # fmt: skip


def main(stage: str) -> None:
    OUT32.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r12.periods12(c)
    run = Run12(c, r12.load_book(c, ps), Costs(), {})
    far = load_far(c, ps)
    ideas = {"inverted": make_idea(far)}
    if stage == "check":
        out = check32(run, far, ps)
        save(OUT32 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        if not out["passes_plan_check"]:
            print("the data check failed: no fit (docs/round32_plan.md)")
    elif stage == "fit":
        if not json.loads((OUT32 / "data_check.json").read_text())["passes_plan_check"]:
            print("the data check failed, so the plan allows no fit")
            return
        res = r12.fit12("inverted", run, ps, ideas)
        save(OUT32 / "inverted_fit.json", res)
        fz = res["frozen"]
        frozen = None if fz is None else {"params": ["k"], "k": fz["k"], "beta": fz["beta"], "sharpe": fz["sharpe"],
                                          "t_nw": fz["t_nw"], "ann_return": fz["ann_return"]}  # fmt: skip
        save(OUT32 / "frozen.json", {"inverted": frozen})
        for g in res["grid"]:
            print({k: g[k] for k in ("k", "ann_return", "t_nw", "years_up", "years", "skipped", "beta", "qualifies")})
    elif stage == "gross":  # the fit years with no costs, a description only
        if not json.loads((OUT32 / "data_check.json").read_text())["passes_plan_check"]:
            return
        gross = Run12(c, run.book, Costs(0.0), {})
        res = r12.fit12("inverted", gross, ps, ideas)
        rows = [{k: g[k] for k in ("k", "ann_return", "t_nw", "raw_ann_return")} for g in res["grid"]]
        save(OUT32 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        fz_path = OUT32 / "frozen.json"
        rule = json.loads(fz_path.read_text())["inverted"] if fz_path.exists() else None
        if rule is None:
            print("nothing frozen")
            return
        res = r12.test12("inverted", rule, run, ps, ideas, ALPHA32)
        save(OUT32 / "inverted_test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
