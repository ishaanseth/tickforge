"""Round 23: momentum that came in small steps, frog in the pan (docs/round23_plan.md), idea 87.

Round 8's machine. Among eligible shares in the top half by 12-to-1-month return, buy the N whose gains came
most continuously (Da, Gurun and Warachka 2014's information discreteness, lowest first).

Usage: python r23.py check | fit | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r8
import r18
from r3common import ROOT, Point, save
from r8 import FIT8, Idea8, Panel, Signals, grid

OUT23 = ROOT / "results" / "round23"
N_TESTS23 = 87  # 86 tests in rounds 1 to 22 and the fund test, 1 idea here
ALPHA23 = 0.05 / N_TESTS23
LOOKBACK = 12  # months
PRICED = 0.8


def past_and_discreteness(p: Panel, s: Signals, t: int) -> tuple[np.ndarray, np.ndarray]:
    """Return from the month end LOOKBACK months back to the last month end, and the share of down days less
    the share of up days over those days, times the return's sign; NaN without enough closes."""
    nan = np.full(len(p.isin), np.nan)
    k = int(np.searchsorted(s.me, t))
    if k < LOOKBACK:
        return nan, nan
    a, b = int(s.me[k - LOOKBACK]), int(s.me[k - 1])
    pret = s.index[b] / s.index[a] - 1.0
    r = p.ret[a + 1 : b + 1].astype(np.float64)
    valid = np.isfinite(r)
    n = valid.sum(axis=0)
    ok = (n >= PRICED * (b - a)) & np.isfinite(pret)
    with np.errstate(divide="ignore", invalid="ignore"):
        up = np.where(valid, r > 0, False).sum(axis=0) / n
        down = np.where(valid, r < 0, False).sum(axis=0) / n
    disc = np.sign(pret) * (down - up)
    return np.where(ok, pret, np.nan), np.where(ok, disc, np.nan)


def frog(p: Panel, s: Signals, t: int, q: Point) -> np.ndarray:
    pret, disc = past_and_discreteness(p, s, t)
    out = np.full(len(p.isin), np.nan)
    el = s.elig.get(t, np.zeros(0, np.int64))
    el = el[np.isfinite(pret[el])]
    if not len(el):
        return out
    order = np.lexsort((el, -pret[el]))  # highest past return first, ties to the earlier stock
    top = el[order[: len(el) // 2]]
    out[top] = -disc[top]
    return out


IDEAS23: dict[str, Idea8] = {"frog": Idea8(frog, grid(n=(20, 40)))}
LABELS23 = {"frog": "87. Frog in the pan"}


def check23(p: Panel, s: Signals) -> dict[str, Any]:
    ends = [int(t) for t in s.me if FIT8[0] <= p.dates[t] <= FIT8[1]]
    counts = [int(np.isfinite(frog(p, s, t, {"n": 40})[s.elig[t]]).sum()) for t in ends]
    share = sum(1 for c in counts if c >= 80) / max(len(counts), 1)
    return {"checked_month_ends": len(ends), "median_scored": float(np.median(counts)), "min_scored": min(counts),
            "share_80_or_more": share, "passes_plan_check": bool(share >= 0.9)}  # fmt: skip


def main(stage: str) -> None:
    OUT23.mkdir(parents=True, exist_ok=True)
    p = r8.load()
    s = r8.signals(p)
    # round 18's fit and test code, pointed at this round's idea, outputs and bar
    r18.IDEAS18, r18.OUT18, r18.ALPHA18 = IDEAS23, OUT23, ALPHA23
    if stage == "check":
        out = check23(p, s)
        save(OUT23 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage in ("fit", "test"):
        r18.main(stage)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
