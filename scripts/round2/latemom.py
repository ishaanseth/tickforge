"""Idea 8 (added before the fit, see docs/round2_plan.md): late-day momentum or
reversal across stocks, closed in the closing cross.

Gao, Han, Li and Zhou (Journal of Financial Economics, 2018) find that the market's
last half hour tends to continue the day's earlier move; this asks whether that holds
across single stocks, and allows the reverse. At a decision time, rank about 200 names by their return over a formation
window, buy the top k and sell the bottom k (or the reverse) at the next second's ask
or bid, $10,000 each, and close every position with a market-on-close order in the
closing cross. Leaving in the cross pays the cross fee instead of a second spread.

    python scripts/round2/latemom.py fit
    python scripts/round2/latemom.py test
"""

from __future__ import annotations

import argparse
import itertools
from typing import Any

import numpy as np
from common import Fees, Point, day_dir, run

from tickforge import scan
from tickforge.costs import CLOSE_CROSS_FEE

DECISIONS = ["15:00", "15:30", "15:45", "15:50"]
FORMATION = ["open", "60", "30"]  # since 9:30, or the last 60 / 30 minutes
DIRECTIONS = ["momentum", "reversal"]
KS = [10, 25]
NOTIONAL = 10_000.0
PX_MIN, PX_MAX = 5.0, 1000.0


def grid_points() -> list[Point]:
    return [
        {"decision": t, "formation": f, "direction": d, "k": k}
        for t, f, d, k in itertools.product(DECISIONS, FORMATION, DIRECTIONS, KS)
    ]


def closing_prices(day: str, snap: scan.Snapshots) -> np.ndarray:
    d = day_dir(day)
    loc = scan.read_directory(d).locate_of()
    c = scan.read(d, "cross.bin", scan.CROSS_DTYPE)
    c = c[(c["type"] == b"C") & (c["price"] > 0)]
    px = dict(zip(c["locate"].tolist(), (c["price"] / 1e4).tolist(), strict=True))
    return np.array([px.get(loc[s], np.nan) for s in snap.symbols])


def day_trades(snap: scan.Snapshots, close: np.ndarray, fees: Fees, pts: list[Point]) -> tuple[np.ndarray, np.ndarray]:
    t0 = snap.ts[0]
    lm = np.log(snap.mid)
    pnl = np.zeros(len(pts))
    cnt = np.zeros(len(pts), dtype=np.int64)
    for i, p in enumerate(pts):
        h, m = map(int, p["decision"].split(":"))
        t = int((scan.hms(h, m) - t0) // scan.SEC)
        start = 0 if p["formation"] == "open" else t - 60 * int(p["formation"])
        f = lm[t] - lm[start]
        e = t + 1
        px = snap.mid[t]
        valid = (
            np.isfinite(f)
            & np.isfinite(snap.bid[e])
            & np.isfinite(snap.ask[e])
            & np.isfinite(close)
            & (px >= PX_MIN)
            & (px <= PX_MAX)
        )
        k = p["k"]
        if valid.sum() < 2 * k:
            continue
        idx = np.nonzero(valid)[0]
        order = idx[np.argsort(f[idx])]
        low, high = order[:k], order[-k:]
        longs, shorts = (high, low) if p["direction"] == "momentum" else (low, high)
        sh_l = np.floor(NOTIONAL / px[longs])
        sh_s = np.floor(NOTIONAL / px[shorts])
        cost = fees.taker + CLOSE_CROSS_FEE
        g_l = sh_l * (close[longs] - snap.ask[e, longs]) - cost * sh_l - fees.sell(close[longs], sh_l)
        g_s = sh_s * (snap.bid[e, shorts] - close[shorts]) - cost * sh_s
        g_s -= fees.sell(snap.bid[e, shorts], sh_s)
        pnl[i] = float(g_l.sum() + g_s.sum())
        cnt[i] = 2 * k
    return pnl, cnt


def evaluate(day_list: list[str], pts: list[Point]) -> dict[str, Any]:
    daily = np.zeros((len(pts), len(day_list)))
    count = np.zeros((len(pts), len(day_list)), dtype=np.int64)
    info: dict[str, Any] = {}
    for j, day in enumerate(day_list):
        snap = scan.read_snapshots(day_dir(day), "slow")
        close = closing_prices(day, snap)
        info[day] = {"symbols": len(snap.symbols), "with_close": int(np.isfinite(close).sum())}
        daily[:, j], count[:, j] = day_trades(snap, close, Fees(day), pts)
        print(day, info[day], flush=True)
    return {"daily": daily, "count": count, "info": info}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "test"])
    run("latemom", ap.parse_args().stage, grid_points(), evaluate)


if __name__ == "__main__":
    main()
