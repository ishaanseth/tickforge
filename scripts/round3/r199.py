"""Round 199: round 198's market breadth with a 5,000 share-day floor (docs/round199_plan.md), idea 289.

Each calendar month, advances less declines over their sum among NSE share-days with at least Rs 50 lakh traded.
Long the Nifty future while the month's reading is above the median of the previous 24 months; otherwise flat or
short. Read at a month's last close, traded at the next close (METHOD rule 1).

Usage: python r199.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import lim185
import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT199 = ROOT / "results" / "round199"
N_TESTS199 = 289  # 288 tests to round 198, 1 idea here
ALPHA199 = 0.05 / N_TESTS199
FIT199 = (201001, 202012)
TEST199 = (202101, 202611)
HISTORY, MIN_HISTORY = 24, 20
MIN_SHARE_DAYS, MIN_VALUE = 5_000, 5e6
MAX_SKIP = 0.10
GRID199 = [{"low": "flat"}, {"low": "short"}]


def readings199(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 broad / -1 narrow / NaN) per month; broad is above the previous HISTORY months' median."""
    out: list[tuple[int, float]] = []
    ms = sorted(vals)
    for k, m in enumerate(ms):
        d, v = vals[m]
        past = [vals[x][1] for x in ms[max(0, k - HISTORY) : k] if math.isfinite(vals[x][1])]
        if math.isfinite(v) and len(past) >= MIN_HISTORY:
            out.append((d, 1.0 if v > float(np.median(past)) else -1.0))
        else:
            out.append((d, math.nan))
    return out


def breadth(ret: np.ndarray, value: np.ndarray) -> float:
    """(advances - declines) / (advances + declines) over share-days with at least MIN_VALUE traded."""
    ok = np.isfinite(ret) & (value >= MIN_VALUE)
    adv, dec = int((ret[ok] > 0).sum()), int((ret[ok] < 0).sum())
    if ok.sum() < MIN_SHARE_DAYS or adv + dec == 0:
        return math.nan
    return (adv - dec) / (adv + dec)


def monthly_breadth() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last share-file day, the month's breadth)."""
    d = lim185.load()
    mo = d["days"] // 100
    out = {}
    for m in np.unique(mo).tolist():
        k = mo == m
        out[int(m)] = (int(d["days"][k][-1]), breadth(d["ret"][k], d["value"][k]))
    return out


def main(stage: str) -> None:
    OUT199.mkdir(parents=True, exist_ok=True)
    reads = readings199(monthly_breadth())
    if stage == "check":
        fit = [s for d, s in reads if FIT199[0] <= d // 100 <= FIT199[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "broad_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT199 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT199 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT199[0] <= d // 100 <= FIT199[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID199:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT199)
            _, xm = monthly(dates, mk, *FIT199)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT199 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT199 / "fit.json", {"grid": rows})
        save(OUT199 / "frozen.json", {"breadth": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT199 / "frozen.json").read_text())["breadth"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST199)
            _, xm = monthly(dates, mk, *TEST199)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA199),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT199 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
