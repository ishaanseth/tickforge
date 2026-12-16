"""Idea 4 of docs/round2_plan.md: intraday flow momentum or reversal.

Every minute from 10:00 to 15:30, rank about 200 liquid names by their return,
signed volume or order-flow imbalance over the last W minutes. Buy the top k and sell
the bottom k (or the reverse), $10,000 each, at the next second's ask or bid, and leave
H minutes later at the bid or ask.

Signed volume and order-flow imbalance are divided by the volume traded in the same
window so that names of different size can be ranked together.

    python scripts/round2/flow.py fit
    python scripts/round2/flow.py test
"""

from __future__ import annotations

import argparse
import itertools
from typing import Any

import numpy as np
from common import Fees, Point, day_dir, run

from tickforge import scan

FEATURES = ["return", "signed_volume", "ofi"]
DIRECTIONS = ["momentum", "reversal"]
WINDOWS = [1, 5, 15, 30]
KS = [1, 3, 10]
HOLDS = [5, 15, 30, 60]
NOTIONAL = 10_000.0
PX_MIN, PX_MAX = 5.0, 1000.0
FIRST, LAST = (10, 0), (15, 30)


def grid_points() -> list[Point]:
    return [
        {"feature": f, "direction": d, "window_min": w, "k": k, "hold_min": h}
        for f, d, w, k, h in itertools.product(FEATURES, DIRECTIONS, WINDOWS, KS, HOLDS)
    ]


def feature(snap: scan.Snapshots, name: str, t: np.ndarray, lag: int) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        if name == "return":
            lm = np.log(snap.mid)
            r: np.ndarray = lm[t] - lm[t - lag]
            return r
        vol = (snap.volume[t] - snap.volume[t - lag]).astype(np.float64)
        src = snap.signed_vol if name == "signed_volume" else snap.ofi
        x = (src[t] - src[t - lag]).astype(np.float64)
        return np.where(vol > 0, x / vol, np.nan)


def day_trades(snap: scan.Snapshots, fees: Fees, pts: list[tuple[int, Point]]) -> tuple[np.ndarray, np.ndarray]:
    t0 = snap.ts[0]
    sec = np.rint((snap.ts - t0) / scan.SEC).astype(np.int64)
    assert (np.diff(sec) == 1).all(), "slow snapshots are not one second apart"
    n = len(sec)
    start = scan.hms(*FIRST) - t0
    stop = scan.hms(*LAST) - t0
    minutes = np.arange(start // scan.SEC, stop // scan.SEC + 1, 60)
    mid = snap.mid
    pnl = np.zeros(len(pts))
    cnt = np.zeros(len(pts), dtype=np.int64)
    for (fname, w), group in _groups(pts, ("feature", "window_min")).items():
        f_all = feature(snap, fname, minutes, 60 * w)
        for h, sub in _groups(group, ("hold_min",)).items():
            e = minutes + 1
            x = e + 60 * h[0]
            keep = x < n
            t, e, x = minutes[keep], e[keep], x[keep]
            f = f_all[keep]
            px = mid[t]
            valid = (
                np.isfinite(f)
                & np.isfinite(snap.bid[e])
                & np.isfinite(snap.ask[e])
                & np.isfinite(snap.bid[x])
                & np.isfinite(snap.ask[x])
                & (px >= PX_MIN)
                & (px <= PX_MAX)
            )
            shares = np.where(valid, np.floor(NOTIONAL / np.where(valid, px, 1.0)), 0.0)
            # profit of a long and of a short in every name at every decision
            buy_in, buy_out = snap.ask[e], snap.bid[x]
            sell_in, sell_out = snap.bid[e], snap.ask[x]
            with np.errstate(invalid="ignore"):
                long_pnl = shares * (buy_out - buy_in) - 2 * fees.taker * shares
                long_pnl -= fees.sell(buy_out, shares)
                short_pnl = shares * (sell_in - sell_out) - 2 * fees.taker * shares
                short_pnl -= fees.sell(sell_in, shares)
            order = np.argsort(np.where(valid, f, np.nan), axis=1)  # NaN sorts last
            nv = valid.sum(axis=1)
            rows = np.arange(len(t))[:, None]
            for p_i, p in sub:
                k = p["k"]
                ok = nv >= 2 * k
                low = order[:, :k]
                high = np.take_along_axis(order, np.clip(nv[:, None] - k + np.arange(k), 0, None), 1)
                if p["direction"] == "momentum":
                    gain = long_pnl[rows, high].sum(1) + short_pnl[rows, low].sum(1)
                else:
                    gain = long_pnl[rows, low].sum(1) + short_pnl[rows, high].sum(1)
                pnl[p_i] = float(gain[ok].sum())
                cnt[p_i] = int(ok.sum()) * 2 * k
    return pnl, cnt


def _groups(items: list[tuple[int, Point]], keys: tuple[str, ...]) -> dict[tuple[Any, ...], list[tuple[int, Point]]]:
    """Group (index, grid point) pairs by the values of `keys`."""
    out: dict[tuple[Any, ...], list[tuple[int, Point]]] = {}
    for i, p in items:
        out.setdefault(tuple(p[k] for k in keys), []).append((i, p))
    return out


def evaluate(day_list: list[str], pts: list[Point]) -> dict[str, Any]:
    indexed = list(enumerate(pts))
    daily = np.zeros((len(pts), len(day_list)))
    count = np.zeros((len(pts), len(day_list)), dtype=np.int64)
    info: dict[str, Any] = {}
    for j, day in enumerate(day_list):
        snap = scan.read_snapshots(day_dir(day), "slow")
        info[day] = {"snapshots": len(snap.ts), "symbols": len(snap.symbols)}
        daily[:, j], count[:, j] = day_trades(snap, Fees(day), indexed)
        print(day, info[day], flush=True)
    return {"daily": daily, "count": count, "info": info}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "test"])
    run("flow", ap.parse_args().stage, grid_points(), evaluate)


if __name__ == "__main__":
    main()
