"""Round 80: following clients' index futures positioning (docs/round80_plan.md), idea 159.

Long the Nifty near future when clients' long share of index futures is above its 20-day median, short below, from
the close after the file (METHOD rule 1). Chosen from round 79's fit years, so its fit is a formality.

Usage: python r80.py fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r77
import r79
from pit import judge
from r3common import ROOT, save, summarise

OUT80 = ROOT / "results" / "round80"
N_TESTS80 = 159  # 158 tests to round 79, 1 idea here
ALPHA80 = 0.05 / N_TESTS80
GRID80 = [{"lookback": 20, "hold": h} for h in (1, 5)]


def follow(sh: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Round 79's client reading flipped: feeding it as FII-level gives +1 above the median."""
    return {"FII": sh["CLIENT"], "CLIENT": sh["CLIENT"]}


def main(stage: str) -> None:
    OUT80.mkdir(parents=True, exist_ok=True)
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    sh = follow(r79.shares(leg.days))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for cfg in GRID80:
            m, x, _, beta, skip = r79.run(leg, sh, "fii_level", cfg, *r79.FIT79, scale=scale)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= r79.MAX_SKIP)
            rows.append({**cfg, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
            print(cfg, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT80 / "gross.json", {"client_follow": [{**{k: w[k] for k in GRID80[0]},
                                                           "ann_return_before_costs": w["ann_return"],
                                                           "t_nw": w["t_nw"]} for w in rows]})  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        keys = ("lookback", "hold", "beta", "sharpe", "t_nw", "ann_return")
        frozen = {"client_follow": None if best is None else {k: best[k] for k in keys}}
        save(OUT80 / "fit.json", {"client_follow": rows})
        save(OUT80 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT80 / "frozen.json").read_text())["client_follow"]
        if rule is None:
            raise SystemExit("nothing frozen")
        cfg = {"lookback": int(rule["lookback"]), "hold": int(rule["hold"])}
        m, x, raw, _, _ = r79.run(leg, sh, "fii_level", cfg, *r79.TEST79, beta=rule["beta"])
        _, x15, _, _, _ = r79.run(leg, sh, "fii_level", cfg, *r79.TEST79, scale=1.5, beta=rule["beta"])
        v = judge(m, x, x15, ALPHA80)
        split: dict[str, Any] = {"before_beta": summarise(m, raw)["ann_return"]}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            mm, xx, *_ = r79.run(leg, sh, "fii_level", cfg, lo, hi, beta=rule["beta"])
            split[tag] = summarise(mm, xx)["ann_return"]
        res = {"client_follow": {"rule": rule, **v, "split": split, "monthly": r77.pairs(m, x)}}
        save(OUT80 / "test.json", res)
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "checks",
                                 "passes")}, split)  # fmt: skip
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
