"""Idea 3 of docs/round2_plan.md: index lead-lag.

When QQQ (or SPY) has moved over the last W seconds and a large stock has not
followed, buy (or sell) 100 shares of the stock at the next 100 ms snapshot's ask (or
bid), hold H seconds and leave at the then bid (or ask). One position per stock.

    python scripts/round2/leadlag.py fit
    python scripts/round2/leadlag.py test
"""

from __future__ import annotations

import argparse
import itertools
from typing import Any

import numpy as np
from common import Fees, Point, day_dir, run

from tickforge import scan

STEP = 0.1  # seconds between fast snapshots
ETFS = {"QQQ", "SPY", "IWM"}
LEADERS = ["QQQ", "SPY"]
WINDOWS = [0.5, 1, 2, 5]
THRESH_BPS = [2, 4, 8, 16]
HOLDS = [1, 5, 30, 120]
SHARES = 100


def grid_points() -> list[Point]:
    return [
        {"leader": ld, "window_s": w, "thresh_bps": th, "hold_s": h}
        for ld, w, th, h in itertools.product(LEADERS, WINDOWS, THRESH_BPS, HOLDS)
    ]


def walk(trig: np.ndarray, hold: int) -> np.ndarray:
    """Keep triggers greedily so that one position is open at a time.

    A trigger at snapshot t enters at t + 1 and leaves at t + 1 + hold; the next trade
    may start at a trigger after that exit.
    """
    if len(trig) == 0:
        return trig
    nxt = np.searchsorted(trig, trig + 1 + hold, side="right")
    keep = []
    i = 0
    while i < len(trig):
        keep.append(i)
        i = nxt[i]
    return trig[np.array(keep, dtype=np.int64)]


def day_trades(snap: scan.Snapshots, fees: Fees, pts: list[Point]) -> tuple[np.ndarray, np.ndarray]:
    logmid = np.log(snap.mid)
    n = len(snap.ts)
    followers = [i for i, s in enumerate(snap.symbols) if s not in ETFS]
    pnl = np.zeros(len(pts))
    cnt = np.zeros(len(pts), dtype=np.int64)
    sigs: dict[tuple[str, float], np.ndarray] = {}
    for leader, w in {(p["leader"], p["window_s"]) for p in pts}:
        lag = round(w / STEP)
        lead = logmid[:, snap.column(leader)]
        dl = np.full(n, np.nan)
        dl[lag:] = lead[lag:] - lead[:-lag]
        ds = np.full((n, len(followers)), np.nan)
        f = logmid[:, followers]
        ds[lag:] = f[lag:] - f[:-lag]
        sigs[(leader, w)] = (dl[:, None] - ds) * 1e4
    for k, p in enumerate(pts):
        s = sigs[(p["leader"], p["window_s"])]
        hold = round(p["hold_s"] / STEP)
        for j, col in enumerate(followers):
            x = s[:, j]
            with np.errstate(invalid="ignore"):
                trig = np.nonzero(np.abs(x) > p["thresh_bps"])[0]
            trig = trig[trig + 1 + hold < n]
            bid, ask = snap.bid[:, col], snap.ask[:, col]
            ok = np.isfinite(bid[trig + 1]) & np.isfinite(ask[trig + 1])
            ok &= np.isfinite(bid[trig + 1 + hold]) & np.isfinite(ask[trig + 1 + hold])
            trig = walk(trig[ok], hold)
            if len(trig) == 0:
                continue
            side = np.sign(x[trig])
            e, xi = trig + 1, trig + 1 + hold
            entry = np.where(side > 0, ask[e], bid[e])
            exit_ = np.where(side > 0, bid[xi], ask[xi])
            sold = np.where(side > 0, exit_, entry)
            sh = np.full(len(trig), SHARES)
            pnl[k] += float(
                (side * (exit_ - entry) * SHARES - 2 * fees.taker * SHARES).sum() - fees.sell(sold, sh).sum()
            )
            cnt[k] += len(trig)
    return pnl, cnt


def evaluate(day_list: list[str], pts: list[Point]) -> dict[str, Any]:
    daily = np.zeros((len(pts), len(day_list)))
    count = np.zeros((len(pts), len(day_list)), dtype=np.int64)
    info: dict[str, Any] = {}
    for j, day in enumerate(day_list):
        snap = scan.read_snapshots(day_dir(day), "fast")
        info[day] = {"snapshots": len(snap.ts), "symbols": snap.symbols}
        daily[:, j], count[:, j] = day_trades(snap, Fees(day), pts)
        print(day, len(snap.ts), snap.symbols, flush=True)
    return {"daily": daily, "count": count, "info": info}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "test"])
    run("leadlag", ap.parse_args().stage, grid_points(), evaluate)


if __name__ == "__main__":
    main()
