"""Round 58: index futures away from max pain on the day before expiry (docs/round58_plan.md), idea 122.

The reverse of round 57's setting D = 1, threshold 0, chosen after seeing round 57's fit years: sell (buy) the
near-month index future if max pain is above (below) the index's close on the day before each Nifty and Bank Nifty
option expiry, and close at the expiry's close. Frozen with no tuning and tested once on 2021 to 2026.

Usage: python r58.py test | fit_years
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from typing import Any

from r3common import ROOT, save, summarise
from r57 import FIT57, KEEP, SYMS, TEST57, Trade, index_closes, monthly57, read_all, trades

OUT58 = ROOT / "results" / "round58"
N_TESTS58 = 122  # 121 tests in rounds 1 to 57 and the fund test, 1 idea here
ALPHA58 = 0.05 / N_TESTS58
DAYS58 = 1
THRESHOLD58 = 0.0


def away(lst: list[Trade]) -> list[Trade]:
    """Round 57's trades with the future's move flipped, so the position is taken against max pain."""
    return [replace(t, ret=-t.ret) for t in lst]


def sleeves58() -> dict[str, list[Trade]]:
    days, book = read_all()
    idx = index_closes()
    return {sym: away(trades(days, book, idx, sym, DAYS58)) for sym in SYMS}


def run58(ts: dict[str, list[Trade]], lo: int, hi: int, scale: float = 1.0, only: str | None = None) -> dict[str, Any]:
    m, x, taken, won = monthly57(ts, THRESHOLD58, lo, hi, scale=scale, only=only)
    return {**summarise(m, x), "trades": taken, "won_share": won / max(taken, 1), "months": m, "x": x}


def main(stage: str) -> None:
    OUT58.mkdir(parents=True, exist_ok=True)
    ts = sleeves58()
    if stage == "fit_years":  # description only: round 57's fit years with the sign flipped
        res = {}
        for tag, scale in (("after_costs", 1.0), ("before_costs", 0.0)):
            r = run58(ts, *FIT57, scale=scale)
            res[tag] = {k: r[k] for k in (*KEEP, "t_nw", "trades", "won_share")}
        save(OUT58 / "fit_years.json", res)
        print(json.dumps(res, indent=1))
    elif stage == "test":
        r = run58(ts, *TEST57)
        s = {k: v for k, v in r.items() if k not in ("months", "x")}
        checks: dict[str, Any] = {"double_costs": {k: run58(ts, *TEST57, scale=2.0)[k] for k in KEEP}}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: run58(ts, lo, hi)[k] for k in KEEP}
        for sym in SYMS:
            checks[sym] = {k: run58(ts, *TEST57, only=sym)[k] for k in KEEP}
        checks["before_costs"] = {k: run58(ts, *TEST57, scale=0.0)[k] for k in KEEP}
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA58)
        rule = {"days_before": DAYS58, "threshold": THRESHOLD58, "direction": "away from max pain"}
        monthly = [[int(a), float(b)] for a, b in zip(r["months"], r["x"], strict=True)]
        out: dict[str, Any] = {
            "rule": rule,
            **s,
            "bar": ALPHA58,
            "passes": passes,
            "checks": checks,
            "monthly": monthly,
        }
        save(OUT58 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
