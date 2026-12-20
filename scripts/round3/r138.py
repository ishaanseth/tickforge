"""Round 138: timing the Nifty with cross-sectional tail risk (docs/round138_plan.md), idea 228.

Each calendar month, the Hill estimator of the left tail of the pooled daily returns of NSE shares (Kelly and Jiang
2014). Long the Nifty future while the latest reading is above the median of earlier months; otherwise flat or short.
Read at a month's last close, traded at the next close (METHOD rule 1).

Usage: python r138.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import r8
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build, close_to_close, market, side_costs

OUT138 = ROOT / "results" / "round138"
N_TESTS138 = 228  # 227 tests to round 137, 1 idea here
ALPHA138 = 0.05 / N_TESTS138
FIT138 = (201001, 202012)
TEST138 = (202101, 202611)
MIN_VALUE, MAX_ABS = 1e6, 0.5
TAIL_Q, MIN_TAIL, MIN_HISTORY = 0.05, 500, 24
MAX_SKIP = 0.10
GRID138 = [{"low": "flat"}, {"low": "short"}]


def hill(r: np.ndarray) -> float:
    """Mean of log(r / u) over returns below u, the 5th percentile; NaN with fewer than MIN_TAIL of them."""
    r = r[np.isfinite(r)]
    if len(r) == 0:
        return math.nan
    u = float(np.quantile(r, TAIL_Q))
    tail = r[r < u]
    if u >= 0 or len(tail) < MIN_TAIL:
        return math.nan
    return float(np.mean(np.log(tail / u)))


def monthly_tail() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last share-file day, tail risk)."""
    p = r8.load()
    mo = p.dates // 100
    out = {}
    for m in np.unique(mo).tolist():
        k = mo == m
        r, v = p.ret[k], p.value[k]
        pool = r[(v >= MIN_VALUE) & np.isfinite(r) & (np.abs(r) < MAX_ABS)]
        out[int(m)] = (int(p.dates[k][-1]), hill(pool))
    return out


def readings(tail: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 high / -1 low / NaN unknown) per month, against the median of all earlier months."""
    out: list[tuple[int, float]] = []
    past: list[float] = []
    for m in sorted(tail):
        d, v = tail[m]
        if math.isfinite(v) and len(past) >= MIN_HISTORY:
            out.append((d, 1.0 if v > float(np.median(past)) else -1.0))
        else:
            out.append((d, math.nan))
        if math.isfinite(v):
            past.append(v)
    return out


def positions(dates: np.ndarray, reads: list[tuple[int, float]], low: str) -> np.ndarray:
    """w[t], held from close t-1 to close t: a reading at close d is traded at close d+1, so it is held from day d+2."""
    w = np.full(len(dates), np.nan)
    at = {int(d): i for i, d in enumerate(dates.tolist())}
    for k, (d, s) in enumerate(reads):
        if d not in at:
            continue
        i = at[d]
        end = at.get(reads[k + 1][0], len(dates) - 2) + 2 if k + 1 < len(reads) else len(dates)
        size = math.nan if not math.isfinite(s) else (1.0 if s > 0 else (0.0 if low == "flat" else -1.0))
        w[i + 2 : end] = size
    return w


def daily(w: np.ndarray, scale: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    m = build("nifty")
    m.cost_scale = scale
    net = close_to_close(m, np.nan_to_num(w))
    buy, sell = side_costs("nifty", scale)
    held = np.nan_to_num(np.r_[0.0, w[:-1]])
    roll = np.zeros(len(net))
    roll[m.expiry] = np.abs(held[m.expiry]) * (buy + sell)  # close the expiring future, open the next
    return m.dates, net - roll, market(m)


def monthly(dates: np.ndarray, x: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    mo = dates // 100
    ms = [q for q in np.unique(mo).tolist() if lo <= q <= hi]
    return np.array(ms, dtype=np.int64), np.array([float(np.nansum(x[mo == q])) for q in ms])


def main(stage: str) -> None:
    OUT138.mkdir(parents=True, exist_ok=True)
    reads = readings(monthly_tail())
    if stage == "check":
        fit = [s for d, s in reads if FIT138[0] <= d // 100 <= FIT138[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        high = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "high_share": high,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT138 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT138 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT138[0] <= d // 100 <= FIT138[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID138:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT138)
            _, xm = monthly(dates, mk, *FIT138)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT138 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT138 / "fit.json", {"grid": rows})
        save(OUT138 / "frozen.json", {"tail": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT138 / "frozen.json").read_text())["tail"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST138)
            _, xm = monthly(dates, mk, *TEST138)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA138),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT138 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
