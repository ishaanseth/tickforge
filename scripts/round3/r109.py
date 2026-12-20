"""Round 109: selling out-of-the-money stock strangles (docs/round109_plan.md), idea 196.

Round 12's delta-hedged short book on the k shares with the most option open interest, selling the call nearest 105%
and the put nearest 95% of the future in place of the at-the-money straddle.

Usage: python r109.py fit | gross
"""

from __future__ import annotations

import math
import sys

import numpy as np
import r10
import r12
from r3common import ROOT, Point, save
from r10 import Ctx10, Period10, iv_one
from r12 import Book12, Costs, Trade, exit_value, path

OUT109 = ROOT / "results" / "round109"
N_TESTS109 = 196  # 195 tests to round 108, 1 idea here
ALPHA109 = 0.05 / N_TESTS109
WING = 0.05


def wings(opts: np.ndarray | None, f: float) -> tuple[np.ndarray, np.ndarray] | None:
    """The traded call above f nearest (1 + WING) f and the traded put below f nearest (1 - WING) f."""
    if opts is None:
        return None
    ok = opts[(opts[:, 4] > 0) & (opts[:, 2] > 0)]
    calls = [r for r in ok if r[1] == 1 and r[0] > f]
    puts = [r for r in ok if r[1] == 0 and r[0] < f]
    if not calls or not puts:
        return None
    c = min(calls, key=lambda r: (abs(r[0] - (1 + WING) * f), r[0]))
    p = min(puts, key=lambda r: (abs(r[0] - (1 - WING) * f), -r[0]))
    return c, p


def delta(f: float, k: float, sig: float, t: float, call: bool) -> float:
    if not (sig > 0 and t > 0):
        return (1.0 if f > k else 0.0) if call else (-1.0 if f < k else 0.0)
    d1 = (math.log(f / k) + 0.5 * sig * sig * t) / (sig * math.sqrt(t))
    n = 0.5 * (1.0 + math.erf(d1 / math.sqrt(2.0)))
    return n if call else n - 1.0


def strangle(c: Ctx10, book: Book12, sym: str, p: Period10, costs: Costs) -> Trade | None:
    px = path(c, sym, p)
    if px is None:
        return None
    f0 = px[0]
    pair = wings(book.get(p.month, {}).get("entry", {}).get(sym), f0)
    if pair is None:
        return None
    years = r10._days(np.array([float(p.expiry)]))[0] - r10._days(c.days[p.entry : p.exit + 1].astype(np.float64))
    t = years / 365.0
    legs_in = [(float(o[0]), bool(o[1] == 1), float(o[2])) for o in pair]
    sigs = [iv_one(prem, f0, k, float(t[0]), call) for k, call, prem in legs_in]
    if any(not math.isfinite(s) for s in sigs):
        return None
    ex = book.get(p.month, {}).get("exit", {}).get(sym)
    legs, sources = 0.0, []
    for k, call, prem in legs_in:
        v, src = exit_value(ex, k, call, px[-1])
        legs += prem - v - costs.opt(prem, f0, sell=True) - costs.opt(v, f0, sell=False)
        sources.append(src)
    hedge, h = 0.0, 0.0
    for j in range(len(px) - 1):
        # the short strangle's delta is minus the legs' deltas, so the hedge holds the legs' deltas in futures
        new = sum(delta(px[j], k, s, float(t[j]), call) for (k, call, _), s in zip(legs_in, sigs, strict=True))
        hedge -= costs.fut(abs(new - h) * px[j], buy=new > h)
        h = new
        hedge += h * (px[j + 1] - px[j])
    hedge -= costs.fut(abs(h) * px[-1], buy=h < 0)
    return Trade((legs + hedge) / f0, legs / f0, hedge / f0, (sources[0], sources[1]))


def make_idea() -> r12.Idea12:
    cache: dict[tuple[str, int, float], Trade | None] = {}

    def strangles(r: r12.Run12, p: Period10, q: Point) -> r12.Row | None:
        k = int(q["k"])
        ts = []
        for s in r12.universe(r.c, p)[:k]:
            key = (s, p.month, r.costs.scale)
            if key not in cache:
                cache[key] = strangle(r.c, r.book, s, p, r.costs)
            ts.append(cache[key])
        got = [t for t in ts if t is not None]
        if len(got) * 2 < k:
            return None
        net = float(np.mean([t.ret for t in got]))
        return r12.Row(p.month, net, float(np.mean([t.legs for t in got])), float(np.mean([t.hedge for t in got])),
                       net, 0.0, len(got))  # fmt: skip

    return r12.Idea12(strangles, r12.grid(k=(20, 50)))


def main(stage: str) -> None:
    OUT109.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r12.periods12(c)
    book = r12.load_book(c, ps)
    ideas = {"strangles": make_idea()}
    if stage in ("fit", "gross"):
        run = r12.Run12(c, book, Costs(scale=0.0 if stage == "gross" else 1.0), {})
        res = r12.fit12("strangles", run, ps, ideas)
        save(OUT109 / f"{stage}.json", res)
        for g in res["grid"]:
            print(stage, g["k"], round(g["ann_return"], 4), round(g["t_nw"], 2), g["years_up"], g["years"],
                  g["skipped"], g["qualifies"])  # fmt: skip
        if stage == "fit":
            fz = res["frozen"]
            keep = ("k", "beta", "sharpe", "t_nw", "ann_return")
            save(OUT109 / "frozen.json", {"strangles": None if fz is None else {k: fz[k] for k in keep}})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
