"""Round 196: the 2-day RSI pullback rule on Nifty futures (docs/round196_plan.md), idea 286.

Long the Nifty future from a close at which the Nifty's 2-day RSI is below L until a close at which it is above 70,
flat otherwise; a state at a close is traded at the next close (METHOD rule 1).

Usage: python r196.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT196 = ROOT / "results" / "round196"
N_TESTS196 = 286  # 285 tests to round 195, 1 idea here
ALPHA196 = 0.05 / N_TESTS196
FIT196 = (200801, 202012)
TEST196 = (202101, 202611)
RSI_DAYS, EXIT = 2, 70.0
DATA196 = ROOT / "data" / "india" / "nifty.json"
MAX_SKIP = 0.10
GRID196 = [{"entry": 5.0}, {"entry": 10.0}]


def load_close() -> tuple[np.ndarray, np.ndarray]:
    """(dates, close) from the Yahoo chart file, in the exchange's time zone; NaN where the close is missing."""
    res = json.loads(DATA196.read_text())["chart"]["result"][0]
    off = int(res["meta"].get("gmtoffset", 0))
    rows = {}
    for t, cl in zip(res["timestamp"], res["indicators"]["quote"][0]["close"], strict=True):
        d = datetime.fromtimestamp(int(t) + off, tz=timezone.utc)
        rows[d.year * 10000 + d.month * 100 + d.day] = math.nan if cl is None else float(cl)
    days = np.array(sorted(rows))
    return days, np.array([rows[k] for k in days])


def rsi(cl: np.ndarray, n: int = RSI_DAYS) -> np.ndarray:
    """Wilder's n-day RSI of the closes; NaN until n changes exist, and on days without a close."""
    out = np.full(len(cl), np.nan)
    up = dn = math.nan
    prev = math.nan
    seen: list[float] = []
    for i in range(len(cl)):
        if not math.isfinite(cl[i]):
            continue
        if math.isfinite(prev):
            ch = cl[i] - prev
            if math.isnan(up):
                seen.append(ch)
                if len(seen) == n:
                    up = float(np.mean([max(x, 0.0) for x in seen]))
                    dn = float(np.mean([max(-x, 0.0) for x in seen]))
            else:
                up = (up * (n - 1) + max(ch, 0.0)) / n
                dn = (dn * (n - 1) + max(-ch, 0.0)) / n
            if math.isfinite(up):
                out[i] = 100.0 if dn == 0 else 100.0 - 100.0 / (1.0 + up / dn)
        prev = cl[i]
    return out


def states(r: np.ndarray, entry: float) -> np.ndarray:
    """+1 in / -1 out at each close; in below entry, out above EXIT, unchanged between; NaN before the first RSI."""
    out = np.full(len(r), np.nan)
    state = math.nan
    for i, v in enumerate(r):
        if math.isfinite(v):
            if math.isnan(state):
                state = -1.0
            if v < entry:
                state = 1.0
            elif v > EXIT:
                state = -1.0
        out[i] = state
    return out


def readings196(entry: float) -> list[tuple[int, float]]:
    """(yyyymmdd, +1 in / -1 out) for every day of the Yahoo file."""
    days, cl = load_close()
    st = states(rsi(cl), entry)
    return [(int(d), float(v)) for d, v in zip(days, st, strict=True)]


def main(stage: str) -> None:
    OUT196.mkdir(parents=True, exist_ok=True)
    reads = readings196(10.0)
    if stage == "check":
        fit = [s for d, s in reads if FIT196[0] <= d // 100 <= FIT196[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_days": len(fit), "share_with_reading": share, "in_share": up,
                               "passes_plan_check": share >= 0.95}  # fmt: skip
        save(OUT196 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT196 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT196[0] <= d // 100 <= FIT196[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID196:
            dates, net, mk = daily(positions(m0.dates, readings196(g["entry"]), "flat"), scale)
            ms, x = monthly(dates, net, *FIT196)
            _, xm = monthly(dates, mk, *FIT196)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT196 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT196 / "fit.json", {"grid": rows})
        save(OUT196 / "frozen.json", {"rsi2": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT196 / "frozen.json").read_text())["rsi2"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, readings196(float(rule["entry"])), "flat"), scale)
            ms, x = monthly(dates, net, *TEST196)
            _, xm = monthly(dates, mk, *TEST196)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"entry": rule["entry"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA196),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT196 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
