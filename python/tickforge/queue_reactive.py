"""Queue-reactive model (Huang, Lehalle & Rosenbaum 2015): calibration and simulation.

Calibration reads a replay tape and, while the spread is one tick, counts the
limit orders (L), cancellations (C) and market orders (M) that hit each best
queue together with the time that queue spent in each size bin. The intensity
for (type, bin) is count / time, the maximum-likelihood estimate for a Poisson
stream whose rate depends only on the bin. Event sizes are kept per (type, bin)
so the simulator can resample them, as in the size-aware variant of Bodor &
Carlier (2024). After a price move the two queues are redrawn from separate
pools: the queue that formed at the vacated price (`reinit_new`, usually thin)
and the queue that was already standing (`reinit_old`). `theta` is the share of queue depletions after which the price
ended up one tick towards the empty side once the spread closed again.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import numpy.typing as npt

from . import _core
from ._dtypes import (
    ADD,
    BUY,
    CANCEL,
    DELETE,
    EXECUTE,
    EXECUTE_PRICE,
    PRICE_SCALE,
    REGULAR,
    REPLACE,
    REPLACE_IN,
    REPLACE_OUT,
    SELL,
    UNKNOWN_REF,
)
from .core import Records

F64 = npt.NDArray[np.float64]
I64 = npt.NDArray[np.int64]
TYPES = ("limit", "cancel", "market")


@dataclass(frozen=True)
class QRModel:
    bin_shares: float
    rates: F64  # (3, bins) per second
    time_in_bin: F64  # seconds, both queues pooled
    counts: I64  # (3, bins)
    sizes: list[list[I64]] = field(repr=False)  # [type][bin] empirical sizes
    reinit: I64 = field(repr=False)
    reinit_new: I64 = field(repr=False)
    reinit_old: I64 = field(repr=False)
    theta: float = 1.0
    tick: float = 0.01

    @property
    def bins(self) -> int:
        return int(self.rates.shape[1])

    def simulate(
        self, T: float, step: float, seed: int, mid0: float = 100.0, split: bool = True
    ) -> dict[str, npt.NDArray[np.generic]]:
        pool: list[int] = []
        offs = [0]
        for ty in range(3):
            for b in range(self.bins):
                s = self.sizes[ty][b]
                if len(s) == 0:  # never observed: fall back to the nearest bin with data
                    near = sorted(range(self.bins), key=lambda j: abs(j - b))
                    s = next(self.sizes[ty][j] for j in near if len(self.sizes[ty][j]))
                pool.extend(int(x) for x in s)
                offs.append(len(pool))
        out: dict[str, npt.NDArray[np.generic]] = _core.qr_simulate(
            self.bins,
            self.bin_shares,
            np.ascontiguousarray(self.rates.ravel()),
            np.asarray(pool, dtype=np.int64),
            np.asarray(offs, dtype=np.int64),
            np.ascontiguousarray(self.reinit, dtype=np.int64),
            self.theta,
            self.tick,
            mid0,
            T,
            step,
            seed,
            np.ascontiguousarray(self.reinit_new if split else np.zeros(0), dtype=np.int64),
            np.ascontiguousarray(self.reinit_old if split else np.zeros(0), dtype=np.int64),
        )
        return out


def calibrate(tape: Records, t0_ns: int, t1_ns: int, bin_shares: float, bins: int, tick: float = 0.01) -> QRModel:
    ts = tape["ts"].astype(np.int64)
    sel = (ts >= t0_ns) & (ts < t1_ns)
    first = int(np.argmax(sel))
    last = int(len(sel) - np.argmax(sel[::-1]))
    tp = tape[max(first - 1, 0) : last]
    ts = tp["ts"].astype(np.int64)
    bid, ask = tp["bid"].astype(np.int64), tp["ask"].astype(np.int64)
    bq, aq = tp["bid_size"].astype(np.int64), tp["ask_size"].astype(np.int64)
    tick_i = round(tick * PRICE_SCALE)
    one_tick = (bid > 0) & (ask - bid == tick_i)
    # State in force between row i and i+1 is the state after row i.
    dt = np.diff(ts).astype(np.float64) / 1e9
    st = one_tick[:-1] & (ts[:-1] >= t0_ns) & (ts[1:] <= t1_ns)

    def bin_of(q: I64) -> I64:
        out: I64 = np.clip(np.floor(q / bin_shares).astype(np.int64), 0, bins - 1)
        return out

    time_in = np.zeros(bins)
    for q in (bq[:-1], aq[:-1]):
        ok = st & (q > 0)
        time_in += np.bincount(bin_of(q[ok]), weights=dt[ok], minlength=bins)[:bins]

    # Events: row i acts on the book as it stood after row i-1.
    typ, side, flags = tp["type"][1:], tp["side"][1:], tp["flags"][1:]
    px, qty = tp["price"][1:].astype(np.int64), tp["qty"][1:].astype(np.int64)
    pb, pa, pbq, paq = bid[:-1], ask[:-1], bq[:-1], aq[:-1]
    in_win = (ts[1:] >= t0_ns) & (ts[1:] < t1_ns)
    ok_state = one_tick[:-1] & ((flags & REGULAR) != 0) & ((flags & UNKNOWN_REF) == 0) & in_win
    at_bid = (side == BUY) & (px == pb)
    at_ask = (side == SELL) & (px == pa)
    is_l = ((typ == ADD) | ((typ == REPLACE) & ((flags & REPLACE_IN) != 0))) & (at_bid | at_ask)
    is_c = ((typ == CANCEL) | (typ == DELETE) | ((typ == REPLACE) & ((flags & REPLACE_OUT) != 0))) & (at_bid | at_ask)
    is_m = ((typ == EXECUTE) | (typ == EXECUTE_PRICE)) & (at_bid | at_ask)
    q_before = np.where(side == BUY, pbq, paq)
    counts = np.zeros((3, bins), dtype=np.int64)
    sizes: list[list[I64]] = []
    for k, mask in enumerate((is_l, is_c, is_m)):
        m = mask & ok_state & (q_before > 0)
        b = bin_of(q_before[m])
        counts[k] = np.bincount(b, minlength=bins)[:bins]
        sizes.append([qty[m][b == j].astype(np.int64) for j in range(bins)])
    rates = counts / np.where(time_in > 0, time_in, np.nan)
    rates = np.nan_to_num(rates, nan=0.0)

    # Depletion episodes: a one-tick spread opens because one best queue emptied;
    # follow it to the next row with a one-tick spread again. The price either
    # moved a tick towards the empty side, stayed, or moved away.
    opened = np.flatnonzero(one_tick[:-1] & (ask[1:] - bid[1:] > tick_i) & (bid[1:] > 0)) + 1
    opened = opened[(ts[opened] >= t0_ns) & (ts[opened] < t1_ns)]
    closes = np.flatnonzero(one_tick)
    nxt = np.searchsorted(closes, opened)
    has = nxt < len(closes)
    i_open, j_close = opened[has], closes[nxt[has]]
    bid_emptied = bid[i_open] < bid[i_open - 1]
    ask_emptied = ask[i_open] > ask[i_open - 1]
    clean = bid_emptied != ask_emptied
    i_open, j_close, bid_emptied = i_open[clean], j_close[clean], bid_emptied[clean]
    mid2 = bid + ask
    d = mid2[j_close] - mid2[i_open - 1]
    sgn = np.where(bid_emptied, -1, 1)
    toward = d == sgn * 2 * tick_i
    stay = d == 0
    theta = float(toward.sum() / max(int(toward.sum() + stay.sum()), 1))
    jt, down = j_close[toward], bid_emptied[toward]
    new_q = np.where(down, aq[jt], bq[jt]).astype(np.int64)  # formed at the vacated price
    old_q = np.where(down, bq[jt], aq[jt]).astype(np.int64)
    keep = (new_q > 0) & (old_q > 0)
    new_q, old_q = new_q[keep], old_q[keep]
    reinit = np.concatenate([new_q, old_q])
    return QRModel(bin_shares, rates, time_in, counts, sizes, reinit, new_q, old_q, float(theta), tick)


@dataclass(frozen=True)
class StylizedFacts:
    mid_changes_per_hour: float
    sign_ac1: float  # lag-1 autocorrelation of successive mid-change signs
    var_ratio: float  # Var(dm, 300 s) / (300 * Var(dm, 1 s)), < 1 means mean reversion
    mean_queue: float


def facts_from_grid(mid: F64, q_bid: F64, q_ask: F64, step_s: float) -> StylizedFacts:
    dm = np.diff(mid)
    nz = np.sign(dm[dm != 0])
    hours = len(dm) * step_s / 3600
    ac1 = float(np.corrcoef(nz[:-1], nz[1:])[0, 1]) if len(nz) > 2 else float("nan")
    k = round(300 / step_s)
    d300 = mid[k:] - mid[:-k]
    v1 = float(np.var(dm))
    vr = float(np.var(d300) / (k * v1)) if v1 > 0 else float("nan")
    return StylizedFacts(float(len(nz) / hours), ac1, vr, float(np.nanmean(np.concatenate([q_bid, q_ask]))))


def one_tick_mid(mid: F64, spread: F64, tick: float = 0.01) -> F64:
    """Mid carried forward from the last row with a one-tick spread.

    The model never leaves a one-tick spread, so data facts are compared on this
    series: half-tick wiggles while the spread is briefly two ticks are dropped.
    """
    ok = np.isfinite(spread) & (np.abs(spread - tick) < tick / 2)
    idx = np.where(ok, np.arange(len(mid)), -1)
    idx = np.maximum.accumulate(idx)
    out: F64 = np.where(idx >= 0, mid[np.maximum(idx, 0)], np.nan)
    first = int(np.argmax(idx >= 0))
    out[:first] = out[first]
    return out
