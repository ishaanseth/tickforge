"""Rounds 41 and 42, a description after the fact: how much of the cheap-minus-dear futures gain in the fit years
came from the shares themselves and how much from the futures closing their gap to the share.

    python scripts/round3/r42split.py

Writes results/round42/split.json. Not a test; it only explains round 42's fit.
"""

from __future__ import annotations

import json
import math

import numpy as np
import r10
import r41
from r3common import save
from r10 import FIT10
from r42 import OUT42


def main() -> None:
    c, ps, moves, ideas = r41.setup41()
    idea = ideas["basis"]

    def share_ret(sym: str, p: r10.Period10) -> float:
        r = c.cash.get(sym)
        if r is None:
            return math.nan
        a = r[p.entry + 1 : p.exit + 1]
        return float(np.prod(1 + a) - 1) if np.isfinite(a).all() else math.nan

    rows = []
    for p in ps:
        if not FIT10[0] <= p.month <= FIT10[1]:
            continue
        held = moves.ret.get(p.month, {})
        sc = r10.scores(c, p, idea, {"n": 20})
        pick = r10.long_short10(sc, held, 20)
        if pick is None:
            continue
        dear, cheap = pick
        fut = float(np.mean([held[s] for s in cheap]) - np.mean([held[s] for s in dear]))
        shr = float(np.nanmean([share_ret(s, p) for s in cheap]) - np.nanmean([share_ret(s, p) for s in dear]))
        gap = float(np.mean([sc[s] for s in cheap]) - np.mean([sc[s] for s in dear]))
        rows.append((fut, shr, gap))
    a = np.array(rows)
    out = {
        "n": 20,
        "periods": len(rows),
        "futures_cheap_minus_dear_month": float(a[:, 0].mean()),
        "shares_cheap_minus_dear_month": float(np.nanmean(a[:, 1])),
        "basis_gap_at_signal": float(a[:, 2].mean()),
    }
    save(OUT42 / "split.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
