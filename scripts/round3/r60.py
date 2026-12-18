"""Round 60: stock futures away from max pain, fewer and more extreme shares (docs/round60_plan.md), idea 124.

Round 59's book with direction away from max pain and D = 1, with the number of shares a side fitted.

Usage: python r60.py fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r10
from r3common import ROOT, save, summarise
from r10 import side_cost10
from r59 import FIT59, KEEP, MAX_SKIP, TEST59, Month59, book59, months59, read_opts

OUT60 = ROOT / "results" / "round60"
N_TESTS60 = 124  # 123 tests in rounds 1 to 59 and the fund test, 1 idea here
ALPHA60 = 0.05 / N_TESTS60
NS = (5, 10, 20)
DAYS60 = 1
AWAY = -1


def run60(ms: list[Month59], n: int, lo: int, hi: int, scale: float = 1.0) -> dict[str, Any]:
    cost = side_cost10(scale)
    months, net, lgs, shs, skipped = [], [], [], [], 0
    for m in ms:
        if not lo <= m.month <= hi:
            continue
        b = book59(m, AWAY, n, cost)
        months.append(m.month)
        if b is None:
            skipped += 1
            b = (0.0, 0.0, 0.0)
        net.append(b[0])
        lgs.append(b[1])
        shs.append(b[2])
    mo = np.array(months, dtype=np.int64)
    x = np.array(net)
    return {**summarise(mo, x), "skipped": skipped, "skip_share": skipped / max(len(months), 1),
            "long": summarise(mo, np.array(lgs)), "short": summarise(mo, np.array(shs)),
            "months_up": float(np.mean(x > 0)) if len(x) else math.nan,
            "series": [[int(a), float(b)] for a, b in zip(mo, x, strict=True)]}  # fmt: skip


def main(stage: str) -> None:
    OUT60.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ms = months59(c, read_opts(c), DAYS60)
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for n in NS:
            s = run60(ms, n, *FIT59, scale=scale)
            ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and s["skip_share"] <= MAX_SKIP)
            rows.append(
                {"n": n, "qualifies": ok, **{k: v for k, v in s.items() if k not in ("series", "long", "short")}}
            )
        if stage == "gross":  # the fit years with no costs, a description only
            save(OUT60 / "gross.json", [{"n": w["n"], "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"],
                                         "sharpe": w["sharpe"]} for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen = None if best is None else {k: best[k] for k in ("n", "sharpe", "t_nw", "ann_return")}
            save(OUT60 / "fit.json", {"grid": rows})
            save(OUT60 / "frozen.json", {"away_from_max_pain": frozen})
            print("frozen", frozen)
        for w in rows:
            print(w["n"], round(w["ann_return"], 4), round(w["sharpe"], 2), round(w["t_nw"], 2), w["years_up"],
                  w["years"], w["skipped"], round(w["months_up"], 2))  # fmt: skip
    elif stage == "test":
        rule = json.loads((OUT60 / "frozen.json").read_text())["away_from_max_pain"]
        if rule is None:
            raise SystemExit("nothing frozen")
        n = int(rule["n"])
        s = run60(ms, n, *TEST59)
        checks: dict[str, Any] = {"double_costs": {k: run60(ms, n, *TEST59, scale=2.0)[k] for k in KEEP},
                                  "before_costs": {k: run60(ms, n, *TEST59, scale=0.0)[k] for k in KEEP}}  # fmt: skip
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: run60(ms, n, lo, hi)[k] for k in KEEP}
        checks["long"] = {k: s["long"][k] for k in KEEP}
        checks["short"] = {k: s["short"][k] for k in KEEP}
        checks["months_up"] = s["months_up"]
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA60)
        res: dict[str, Any] = {"rule": rule, **{k: v for k, v in s.items() if k not in ("long", "short")},
                               "bar": ALPHA60, "passes": passes, "checks": checks}  # fmt: skip
        save(OUT60 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
