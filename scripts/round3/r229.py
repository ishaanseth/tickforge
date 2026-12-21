"""Round 229: three fit-year near misses held together (docs/round229_plan.md), idea 319.

Round 213's Nifty timing against emerging markets (flat when India led), round 219's Nifty skew trade and round 224's
Bank Nifty skew trade (3% wings), each beyond its own market with its own fit beta, weighted by the inverse of its
fit-year volatility.

Usage: python r229.py fit | gross | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace

import numpy as np
import r7
import r213
import r219
import r224
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT229 = ROOT / "results" / "round229"
N_TESTS229 = 319  # 318 tests to round 228, 1 idea here
ALPHA229 = 0.05 / N_TESTS229
FIT229 = (200901, 202012)
TEST229 = (202101, 202611)
SLEEVES = ("r213", "r219", "r224")

Leg = tuple[np.ndarray, np.ndarray, np.ndarray]  # months, returns, market


class Book:
    def __init__(self) -> None:
        self.m0 = build("nifty")
        self.reads = r213.readings213()
        self.cn = r7.load_ctx()
        self.cb = r224.load()

    def legs(self, lo: int, hi: int, scale: float) -> dict[str, Leg]:
        dates, net, mk = daily(positions(self.m0.dates, self.reads, "flat"), scale)
        ms, x = monthly(dates, net, lo, hi)
        _, xm = monthly(dates, mk, lo, hi)
        m19, r19, k19, _, _ = r219.run(replace(self.cn, scale=scale), 0.03, lo, hi)
        m24, r24, k24, _, _ = r224.run(replace(self.cb, scale=scale), 0.03, lo, hi)
        return {"r213": (np.asarray(ms), np.asarray(x), np.asarray(xm)), "r219": (m19, r19, k19),
                "r224": (m24, r24, k24)}  # fmt: skip


def combine(legs: dict[str, Leg], betas: dict[str, float], w: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """(months, book returns): each sleeve's return less its beta times its market, weighted; a missing month is 0."""
    parts = {k: dict(zip(v[0].tolist(), (v[1] - betas[k] * v[2]).tolist(), strict=True)) for k, v in legs.items()}
    months = sorted(set().union(*parts.values()))
    out = np.array([sum(w[k] * parts[k].get(m, 0.0) for k in legs) for m in months])
    return np.array(months, dtype=np.int64), out


def main(stage: str) -> None:
    OUT229.mkdir(parents=True, exist_ok=True)
    book = Book()
    if stage in ("fit", "gross"):
        legs = book.legs(*FIT229, scale=0.0 if stage == "gross" else 1.0)
        betas = {k: excess_over_market(v[0], v[1], v[2])[1] for k, v in legs.items()}
        vols = {k: float(np.std(v[1] - betas[k] * v[2], ddof=1)) for k, v in legs.items()}
        inv = {k: 1.0 / vols[k] for k in legs}
        w = {k: inv[k] / sum(inv.values()) for k in legs}
        m, x = combine(legs, betas, w)
        s = summarise(m, x)
        ex = {k: (v[1] - betas[k] * v[2]) for k, v in legs.items()}
        common = sorted(set.intersection(*(set(v[0].tolist()) for v in legs.values())))
        cols = [np.array([dict(zip(legs[k][0].tolist(), ex[k].tolist(), strict=True))[c] for c in common])
                for k in SLEEVES]  # fmt: skip
        corr = np.corrcoef(np.vstack(cols)).round(3).tolist()
        qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
        row = {**s, "betas": betas, "vols": vols, "weights": w, "correlations": corr, "qualifies": qual,
               "monthly": [[int(a), float(v)] for a, v in zip(m, x, strict=True)]}  # fmt: skip
        print(stage, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], w, corr)
        if stage == "gross":
            save(OUT229 / "gross.json", {"ann_return_before_costs": s["ann_return"], "t_nw": s["t_nw"]})
            return
        save(OUT229 / "fit.json", row)
        save(OUT229 / "frozen.json", {"three_sleeves": {"betas": betas, "weights": w, **{k: s[k] for k in (
            "sharpe", "t_nw", "ann_return")}} if qual else None})  # fmt: skip
        print("frozen", qual)
        return
    if stage == "test":
        rule = json.loads((OUT229 / "frozen.json").read_text())["three_sleeves"]
        if rule is None:
            raise SystemExit("nothing frozen")
        m, x = combine(book.legs(*TEST229, scale=1.0), rule["betas"], rule["weights"])
        _, x15 = combine(book.legs(*TEST229, scale=1.5), rule["betas"], rule["weights"])
        out = {"rule": rule, **judge(m, x, x15, ALPHA229), "monthly": [[int(a), float(v)] for a, v in
                                                                        zip(m, x, strict=True)]}  # fmt: skip
        save(OUT229 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years",
                                   "passes")})  # fmt: skip
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
