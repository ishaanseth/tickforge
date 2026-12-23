"""Crypto round C4: Bitcoin held over the UTC day before and the day of each scheduled Fed announcement
(docs/crypto/C4_plan.md)."""

from __future__ import annotations

import json
import sys
from datetime import timedelta
from typing import Any

import c1
import c2
import numpy as np

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
import r33
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C4"
CRYPTO_N = 13


def holding(dates: np.ndarray, ann: list[int]) -> np.ndarray:
    held = set()
    for a in ann:
        d = c2.to_date(a)
        for x in (d - timedelta(days=1), d):
            held.add(x.year * 10000 + x.month * 100 + x.day)
    return np.array([1.0 if int(x) in held else 0.0 for x in dates])


def describe(d: np.ndarray, c: np.ndarray, pos: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    m, g = monthly(d, c1.daily(c, pos, gross=True), lo, hi)
    return {"before_costs": summarise(m, g), "days_held": float(pos[(d >= lo) & (d <= hi)].sum()),
            "after_tax_tds_recovered": summarise(m, c1.after_tax(d, c, pos, lo, hi, True)),
            "after_tax_tds_lost": summarise(m, c1.after_tax(d, c, pos, lo, hi, False))}  # fmt: skip


def run(stage: str) -> None:
    d, c = c1.closes()
    pos = holding(d, r33.announcements())
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "fit":
        m, r = monthly(d, c1.daily(c, pos), *c1.FIT)
        s = summarise(m, r)
        out = {"fomc": {**s, **describe(d, c, pos, *c1.FIT), "qualifies": qualifies(s)}}
        o = out["fomc"]
        print(
            f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']}",
            f"gross {o['before_costs']['ann_return']:.3f} days {o['days_held']}",
            o["qualifies"],
        )
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        return
    if not json.loads((OUT / "fit.json").read_text())["fomc"]["qualifies"]:
        print("did not qualify: no test")
        return
    bar = 0.05 / CRYPTO_N
    m, r = monthly(d, c1.daily(c, pos), *c1.TEST)
    _, r15 = monthly(d, c1.daily(c, pos, scale=1.5), *c1.TEST)
    o = {**judge(m, r, r15, bar), **describe(d, c, pos, *c1.TEST), "idea": "fomc",
         "monthly": [[int(a), float(b)] for a, b in zip(m, r, strict=True)]}  # fmt: skip
    (OUT / "test_fomc.json").write_text(json.dumps(o, indent=1))
    print(f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])


if __name__ == "__main__":
    run(sys.argv[1])
