"""Round 181: following domestic institutions in index futures (docs/round181_plan.md), idea 271.

Long the Nifty future when DIIs' net index futures position, over all index futures longs, is above its median of the
previous 250 file days, short when at or below; read every H file days and traded at the next close (METHOD rule 1).

Usage: python r181.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r138
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r79 import parse79

OUT181 = ROOT / "results" / "round181"
DATA181 = ROOT / "data" / "nseoi"
N_TESTS181 = 271  # 270 tests to round 180, 1 idea here
ALPHA181 = 0.05 / N_TESTS181
FIT181 = (201304, 202012)
TEST181 = (202101, 202611)
MEDIAN_DAYS, MIN_MEDIAN = 250, 200
GRID181: list[dict[str, Any]] = [{"hold": 5}, {"hold": 20}]


def dii_net(rows: dict[str, tuple[float, float]]) -> float:
    """(DII long - DII short) / total index futures long; NaN without both rows."""
    d, t = rows.get("DII"), rows.get("TOTAL")
    if not d or not t or t[0] <= 0:
        return math.nan
    return (d[0] - d[1]) / t[0]


def dii_share() -> tuple[np.ndarray, np.ndarray]:
    """(file days, DIIs' net index futures position over all index futures longs)."""
    files = sorted(DATA181.glob("2*.csv"))
    days = np.array([int(p.stem) for p in files])
    out = np.array([dii_net(parse79(p.read_text(errors="replace"))) for p in files])
    return days, out


def readings(days: np.ndarray, x: np.ndarray, hold: int) -> list[tuple[int, float]]:
    """(day, +1 up / -1 down / NaN) on every `hold`-th file day, against the previous MEDIAN_DAYS days."""
    out = []
    for i in range(0, len(days), hold):
        past = x[max(0, i - MEDIAN_DAYS) : i]
        past = past[np.isfinite(past)]
        if not math.isfinite(x[i]) or len(past) < MIN_MEDIAN:
            out.append((int(days[i]), math.nan))
        else:
            out.append((int(days[i]), 1.0 if x[i] > float(np.median(past)) else -1.0))
    return out


def series(dates0: np.ndarray, reads: list[tuple[int, float]], lo: int, hi: int, scale: float,
           beta: float | None = None) -> tuple[np.ndarray, np.ndarray, float]:  # fmt: skip
    dates, net, mk = r138.daily(r138.positions(dates0, reads, "short"), scale)
    ms, x = r138.monthly(dates, net, lo, hi)
    _, xm = r138.monthly(dates, mk, lo, hi)
    xb, b = excess_over_market(ms, x, xm, beta)
    return ms, xb, b


def main(stage: str) -> None:
    OUT181.mkdir(parents=True, exist_ok=True)
    days, x = dii_share()
    dates0 = build("nifty").dates
    if stage == "check":
        reads = readings(days, x, 1)
        fit = [s for d, s in reads if FIT181[0] <= d // 100 <= FIT181[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        res = {"fit_days": len(fit), "share_with_reading": share, "passes_plan_check": share >= 0.9}
        save(OUT181 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT181 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID181:
            reads = readings(days, x, g["hold"])
            ms, xb, beta = series(dates0, reads, *FIT181, scale)
            fmo = {d // 100 for d, s in reads if FIT181[0] <= d // 100 <= FIT181[1] and math.isfinite(s)}
            skip = 1 - len(fmo) / len(ms)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= 0.10)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT181 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT181 / "fit.json", {"grid": rows})
        save(OUT181 / "frozen.json", {"dii": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT181 / "frozen.json").read_text())["dii"]
        if rule is None:
            raise SystemExit("nothing frozen")
        reads = readings(days, x, int(rule["hold"]))
        beta = float(rule["beta"])
        xs = {sc: series(dates0, reads, *TEST181, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"hold": rule["hold"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA181),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT181 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
