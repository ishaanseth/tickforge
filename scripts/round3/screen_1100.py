"""A screen, not a round: on how many Nifty expiry days of June 2021 to December 2023 did the 11:00 at-the-money
straddle cost more than a forecast from that morning's realised variance? No profit is computed and no day after 2023
is read. If it is nearly every day, selling on the gap is round 262's straddle again (docs/screens_24dec2026.md).

Usage: HF262=/path/to/dataset python screen_1100.py
"""

from __future__ import annotations

import json
import math
from typing import Any

import numpy as np
import pandas as pd
import r262
from r3common import ROOT, save

OUT = ROOT / "results" / "screens" / "expiry_1100.json"
FIT = (20210601, 20231231)
NOON, END = 1100, 1530


def five_minute_variance(t: np.ndarray, close: np.ndarray, lo: int, hi: int) -> float:
    """Sum of squared 5-minute log returns of the index between two clock times (hhmm)."""
    k = (t >= lo) & (t <= hi) & (t % 5 == 0)
    r = np.diff(np.log(close[k]))
    return float((r**2).sum()) if len(r) >= 10 else math.nan


def straddle_value(gap: float, s: float) -> float:
    """Expected |move + gap| for a normal move with standard deviation s (index points)."""
    if s <= 0:
        return abs(gap)
    z = gap / s
    return gap * math.erf(z / math.sqrt(2)) + 2 * s * math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def main() -> None:
    ix = pd.read_parquet(r262.HF / "index" / "NIFTY.parquet", columns=["timestamp", "close", "trading_day"])
    ix["d"], ix["t"] = r262.day_int(ix["trading_day"]), r262.hhmm(ix["timestamp"])
    ix = ix[(ix["d"] >= FIT[0]) & (ix["d"] <= FIT[1]) & (ix["t"] >= 915)]
    morning, rest, spot = {}, {}, {}
    for d, g in ix.groupby("d"):
        t, c = g["t"].to_numpy(), g["close"].to_numpy()
        a, b = five_minute_variance(t, c, 915, NOON), five_minute_variance(t, c, NOON, END)
        if math.isfinite(a) and math.isfinite(b) and (t <= NOON).any():
            morning[int(d)], rest[int(d)], spot[int(d)] = a, b, float(c[t <= NOON][-1])
    shape = sum(rest.values()) / sum(morning.values())
    rows: list[dict[str, Any]] = []
    for f in sorted((r262.HF / "options" / "NIFTY").glob("*.parquet")):
        d = int(f.stem.replace("-", ""))
        if d not in spot:
            continue
        o = pd.read_parquet(f, columns=["timestamp", "close", "trading_day", "strike", "option_type"])
        k = round(spot[d] / 50) * 50
        o = o[(r262.day_int(o["trading_day"]) == d) & (o["strike"] == k)]
        t = r262.hhmm(o["timestamp"])
        o = o[(t <= NOON) & (t > NOON - 45)]  # 10:56 to 11:00 (1055 < hhmm <= 1100)
        legs = [o[o["option_type"] == x].sort_values("timestamp")["close"].to_numpy() for x in ("CE", "PE")]
        if min(len(x) for x in legs) == 0:
            continue
        fair = straddle_value(spot[d] - k, spot[d] * math.sqrt(morning[d] * shape))
        rows.append({"d": d, "price": float(legs[0][-1] + legs[1][-1]), "forecast": fair})
    over = np.array([r["price"] > r["forecast"] for r in rows])
    ratio = np.array([r["price"] / r["forecast"] for r in rows])
    yr = np.array([r["d"] // 10000 for r in rows])
    res = {"expiry_days": len(rows), "rest_over_morning_variance": shape, "share_dearer_than_forecast":
           float(over.mean()), "by_year": {str(y): float(over[yr == y].mean()) for y in np.unique(yr)},
           "median_price_over_forecast": float(np.median(ratio)), "quartiles_price_over_forecast":
           [float(x) for x in np.quantile(ratio, [0.25, 0.75])]}  # fmt: skip
    save(OUT, res)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
