"""Ideas 1 and 2 of docs/round2_plan.md: trade the closing or opening auction imbalance.

At a decision time, read each stock's first imbalance message at or after it and the
book 1 ms later. Buy at the ask when buyers are unmatched (sell at the bid when sellers
are), walking up to 3 levels, and close the position in the cross.

    python scripts/round2/auction.py fit close     # grid on the 8 fit days
    python scripts/round2/auction.py test close    # frozen rule, once, on the test days
"""

from __future__ import annotations

import argparse
import itertools
from dataclasses import dataclass
from typing import Any

import numpy as np
from common import TICK, Fees, Point, day_dir, run

from tickforge import scan
from tickforge.costs import CLOSE_CROSS_FEE, OPEN_CROSS_FEE

MS = 1_000_000
GRID: dict[str, dict[str, Any]] = {
    "close": {
        "tau": ["15:50:05", "15:52:00", "15:54:30", "15:57:00", "15:59:00", "15:59:45"],
        "moc_cutoff": "15:55:00",
        "fee": CLOSE_CROSS_FEE,
        "type": b"C",
    },
    "open": {
        "tau": ["09:28:05", "09:29:00", "09:29:45"],
        "moc_cutoff": None,
        "fee": OPEN_CROSS_FEE,
        "type": b"O",
    },
}
SIGNALS = ["near", "far", "ref"]
MIN_EDGE_BPS = [0, 5, 10, 20, 40, 80]
MIN_RATIO = [0, 0.1, 0.5, 1, 3]
SIZES = [100, 500, 2000]
PX_MIN, PX_MAX = 5.0, 1000.0


def ns(hhmmss: str) -> int:
    h, m, s = hhmmss.split(":")
    return scan.hms(int(h), int(m), float(s))


@dataclass
class Candidates:
    """Every stock that could be traded at one decision time on one day."""

    symbol: list[str]
    side: np.ndarray  # +1 buy (buyers unmatched), -1 sell
    ts: np.ndarray
    imbalance: np.ndarray
    ratio: np.ndarray
    signal: dict[str, np.ndarray]  # dollars, NaN where not published
    px: np.ndarray  # (n, 3) entry side prices, dollars
    qty: np.ndarray  # (n, 3)
    moc: np.ndarray  # exit is a market-on-close order that always fills
    cross_px: np.ndarray  # NaN if the stock did not cross
    after_px: np.ndarray  # where an unfilled position is closed, before the tick
    final_side: np.ndarray
    final_imb: np.ndarray


def load_day(day: str, which: str) -> tuple[dict[str, Any], list[Candidates]]:
    cfg = GRID[which]
    d = day_dir(day)
    sym_of = scan.read_directory(d).symbol_of()
    noii = scan.read(d, "noii.bin", scan.NOII_DTYPE)
    book = scan.read(d, "noii_book.bin", scan.NOII_BOOK_DTYPE)
    cross = scan.read(d, "cross.bin", scan.CROSS_DTYPE)

    book_of = np.full(len(noii), -1, dtype=np.int64)
    book_of[book["idx"].astype(np.int64)] = np.arange(len(book))
    keep = noii["cross_type"] == cfg["type"]
    idx_all = np.nonzero(keep)[0]
    msgs = noii[idx_all]
    order = np.argsort(msgs["ts"], kind="stable")
    idx_all, msgs = idx_all[order], msgs[order]

    cx = cross[cross["type"] == cfg["type"]]
    n_loc = 65536
    cross_px = np.full(n_loc, np.nan)
    cross_ts = np.full(n_loc, np.iinfo(np.int64).max)
    cross_bid = np.full(n_loc, np.nan)
    cross_ask = np.full(n_loc, np.nan)
    good = cx["price"] > 0
    loc = cx["locate"][good].astype(np.int64)
    cross_px[loc] = cx["price"][good] / 1e4
    cross_ts[loc] = cx["ts"][good]
    cross_bid[loc] = np.where(cx["bid"][good] > 0, cx["bid"][good] / 1e4, np.nan)
    cross_ask[loc] = np.where(cx["ask"][good] > 0, cx["ask"][good] / 1e4, np.nan)

    # last imbalance message before each stock's cross decides imbalance-only fills
    final_side = np.zeros(n_loc, dtype=np.int64)
    final_imb = np.zeros(n_loc, dtype=np.int64)
    before = msgs["ts"] <= cross_ts[msgs["locate"].astype(np.int64)]
    m = msgs[before]
    rev = m[::-1]
    _, first = np.unique(rev["locate"], return_index=True)
    last = rev[first]
    ll = last["locate"].astype(np.int64)
    final_side[ll] = np.where(last["dir"] == b"B", 1, np.where(last["dir"] == b"S", -1, 0))
    final_imb[ll] = last["imbalance"]

    out = []
    info: dict[str, Any] = {"noii": len(msgs), "crosses": int(good.sum())}
    for tau in cfg["tau"]:
        t0 = ns(tau)
        after = msgs["ts"] >= t0
        sub, sidx = msgs[after], idx_all[after]
        _, first = np.unique(sub["locate"], return_index=True)
        sub, sidx = sub[first], sidx[first]
        locs = sub["locate"].astype(np.int64)
        bi = book_of[sidx]
        ok = (bi >= 0) & np.isin(sub["dir"], [b"B", b"S"]) & (sub["ts"] < cross_ts[locs])
        sub, locs, bi = sub[ok], locs[ok], bi[ok]
        side = np.where(sub["dir"] == b"B", 1, -1)
        top = book["lat1"][bi]
        px = np.where(side[:, None] > 0, top["ask"], top["bid"]).astype(np.float64) / 1e4
        qty = np.where(side[:, None] > 0, top["asz"], top["bsz"]).astype(np.int64)
        qty[px <= 0] = 0
        paired = sub["paired"].astype(np.float64)
        ratio = np.where(paired > 0, sub["imbalance"] / np.maximum(paired, 1), np.inf)
        signal = {}
        for k in SIGNALS:
            v = sub[k].astype(np.float64) / 1e4
            signal[k] = np.where(v > 0, v, np.nan)
        decide = sub["ts"] + MS
        moc = decide < ns(cfg["moc_cutoff"]) if cfg["moc_cutoff"] else np.zeros(len(sub), dtype=bool)
        after_px = np.where(side > 0, cross_bid[locs] - TICK, cross_ask[locs] + TICK)
        out.append(
            Candidates(
                symbol=[sym_of.get(int(x), "?") for x in locs],
                side=side,
                ts=sub["ts"],
                imbalance=sub["imbalance"],
                ratio=ratio,
                signal=signal,
                px=px,
                qty=qty,
                moc=moc,
                cross_px=cross_px[locs],
                after_px=after_px,
                final_side=final_side[locs],
                final_imb=final_imb[locs],
            )
        )
        info[tau] = len(sub)
    return info, out


def trades(c: Candidates, q: int, fees: Fees, cross_fee: float) -> dict[str, np.ndarray]:
    """Size, entry, exit and profit of every candidate at size cap q."""
    avail = c.qty.sum(axis=1)
    size = np.minimum(np.minimum(avail, c.imbalance // 10), q).astype(np.int64)
    left = size.copy()
    cost = np.zeros(len(size))
    for lvl in range(3):
        take = np.minimum(left, c.qty[:, lvl])
        cost += take * np.nan_to_num(c.px[:, lvl])
        left -= take
    with np.errstate(invalid="ignore", divide="ignore"):
        vwap = np.where(size > 0, cost / size, np.nan)
    io_fill = (c.final_side == c.side) & (c.final_imb >= size)
    filled = (c.moc | io_fill) & np.isfinite(c.cross_px)
    exit_px = np.where(filled, c.cross_px, c.after_px)
    # no cross and no quote to leave at: charge 1% against the position
    missing = ~np.isfinite(exit_px)
    exit_px = np.where(missing, vwap * (1 - 0.01 * c.side), exit_px)
    exit_fee = np.where(filled, cross_fee, fees.taker)
    gross = c.side * (exit_px - vwap) * size
    sold_px = np.where(c.side > 0, exit_px, vwap)
    pnl = gross - size * (fees.taker + exit_fee) - fees.sell(sold_px, size)
    with np.errstate(invalid="ignore", divide="ignore"):
        edge = {k: c.side * (c.signal[k] - vwap) / vwap * 1e4 for k in SIGNALS}
    ok = (size > 0) & (vwap >= PX_MIN) & (vwap <= PX_MAX)
    return {"pnl": pnl, "edge": edge, "ok": ok, "filled": filled, "size": size}


def grid_points(which: str) -> list[Point]:
    return [
        {"tau": tau, "signal": sig, "min_edge_bps": e, "min_ratio": r, "q": q}
        for tau, sig, e, r, q in itertools.product(GRID[which]["tau"], SIGNALS, MIN_EDGE_BPS, MIN_RATIO, SIZES)
    ]


def evaluate(which: str, day_list: list[str], pts: list[Point]) -> dict[str, Any]:
    taus = GRID[which]["tau"]
    daily = np.zeros((len(pts), len(day_list)))
    count = np.zeros((len(pts), len(day_list)), dtype=np.int64)
    fills = np.zeros((len(pts), len(day_list)), dtype=np.int64)
    info: dict[str, Any] = {}
    for j, day in enumerate(day_list):
        info[day], cands = load_day(day, which)
        fees = Fees(day)
        cache: dict[tuple[str, int], dict[str, Any]] = {}
        for i, p in enumerate(pts):
            key = (p["tau"], p["q"])
            if key not in cache:
                cache[key] = trades(cands[taus.index(p["tau"])], p["q"], fees, GRID[which]["fee"])
            t = cache[key]
            c = cands[taus.index(p["tau"])]
            with np.errstate(invalid="ignore"):
                m = t["ok"] & (t["edge"][p["signal"]] >= p["min_edge_bps"]) & (c.ratio >= p["min_ratio"])
            daily[i, j] = t["pnl"][m].sum()
            count[i, j] = m.sum()
            fills[i, j] = (t["filled"] & m).sum()
        print(day, info[day], flush=True)
    if len(pts) == 1:
        info["cross_fills"] = fills[0].tolist()
    return {"daily": daily, "count": count, "info": info}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "test"])
    ap.add_argument("which", choices=["close", "open"])
    a = ap.parse_args()

    def ev(day_list: list[str], pts: list[Point]) -> dict[str, Any]:
        return evaluate(a.which, day_list, pts)

    run(f"auction_{a.which}", a.stage, grid_points(a.which), ev)


if __name__ == "__main__":
    main()
