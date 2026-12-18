"""Round 62 diagnostics, run after the test and reported as description only (not tests).

1. Costs: the frozen book on the test months with every part's costs scaled by 1.25 and 1.5.
2. Timing: parts B and C ranked on information from the close two trading days before expiry instead of one, while
   still trading from the close one day before expiry to the expiry's close. This asks whether the result needs the
   closing prices and open interest of the very day the trade is made.

Usage: python r62diag.py
"""

from __future__ import annotations

import json
import math
import pickle
import zipfile
from typing import Any

import numpy as np
import r10
import r59
import r61
import r62
from r3common import save, summarise
from r9 import DATA9, file_for
from r10 import Ctx10, contract, price

CACHE = DATA9 / "stockopt62lag.pkl"
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")


def lag_opts(c: Ctx10) -> dict[int, dict[str, np.ndarray]]:
    if CACHE.exists():
        out: dict[int, dict[str, np.ndarray]] = pickle.loads(CACHE.read_bytes())  # noqa: S301 - our own cache
        return out
    out = {}
    for a, b in zip(c.expiries, c.expiries[1:], strict=False):
        i = b - 2
        if i <= a:
            continue
        path = file_for(int(c.days[i]))
        assert path is not None
        with zipfile.ZipFile(path) as z:
            name = next(x for x in z.namelist() if x.lower().endswith(".csv"))
            out[i] = r59.parse59(z.read(name).decode("utf-8", "replace"), int(c.days[b]))
    CACHE.write_bytes(pickle.dumps(out))
    return out


def lagged_b(c: Ctx10, opts: dict[int, dict[str, np.ndarray]]) -> list[r59.Month59]:
    """Gap from two days before expiry; return from one day before to the expiry, as round 59."""
    out = []
    for a, e in zip(c.expiries, c.expiries[1:], strict=False):
        g_day, s = e - 2, e - 1
        if g_day <= a:
            continue
        ex = int(c.days[e])
        gap, ret = {}, {}
        for sym, rows in opts.get(g_day, {}).items():
            g = r59.pain_gap(rows, price(contract(c.fut[g_day].get(sym), ex)))
            f0, f1 = price(contract(c.fut[s].get(sym), ex)), price(contract(c.fut[e].get(sym), ex))
            if not (math.isfinite(g) and math.isfinite(f0) and math.isfinite(f1)):
                continue
            r = f1 / f0 - 1.0
            if abs(r) <= r59.MAX_MOVE:
                gap[sym], ret[sym] = g, r
        out.append(r59.Month59(ex // 100, gap, ret, 0))
    return out


def lagged_c(c: Ctx10) -> list[r61.Month61]:
    """Month's return to two days before expiry; trade from one day before, as round 61."""
    out = []
    for a, e in zip(c.expiries, c.expiries[1:], strict=False):
        s = e - 1
        if s - 1 <= a:
            continue
        ex = int(c.days[e])
        score, ret = {}, {}
        for sym, fut in c.fut[s].items():
            r = r61.last_move(price(contract(fut, ex)), price(contract(c.fut[e].get(sym), ex)),
                              float(c.cash[sym][e]) if sym in c.cash else math.nan)  # fmt: skip
            sc = r61.compounded(c.cash.get(sym), a + 1, s - 1)
            if math.isfinite(r) and math.isfinite(sc):
                score[sym], ret[sym] = sc, r
        out.append(r61.Month61(ex // 100, score, ret))
    return out


def main() -> None:
    w = json.loads((r62.OUT62 / "frozen.json").read_text())["weights"]
    out: dict[str, Any] = {"note": "diagnostics after the test, description only"}
    for scale in (1.25, 1.5):
        parts = r62.build(scale)
        out[f"costs_x{scale}"] = {k: summarise(*r62.combine(parts, w, *r62.TEST62))[k] for k in KEEP}
    parts = r62.build()
    c = r10.load10()
    lo, hi = r62.FIT62[0], r62.TEST62[1]
    lagged = dict(parts)
    lagged["away_from_max_pain"] = {m: v for m, v in r59.run59(lagged_b(c, lag_opts(c)), -1, lo, hi)["series"]}
    lagged["month_winners"] = {m: v for m, v in r61.run61(lagged_c(c), 20, lo, hi)["series"]}
    out["signal_a_day_earlier"] = {
        "book": {k: summarise(*r62.combine(lagged, w, *r62.TEST62))[k] for k in KEEP},
        "parts": r62.part_stats({k: lagged[k] for k in ("away_from_max_pain", "month_winners")}, *r62.TEST62),
    }
    save(r62.OUT62 / "diagnostics.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
