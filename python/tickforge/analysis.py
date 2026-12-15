"""Microstructure analytics on replay tapes and backtest output."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from ._dtypes import ADD, BUY, EXECUTE, EXECUTE_PRICE, PRICE_SCALE, REGULAR, UNKNOWN_REF
from .core import BacktestResult

F64 = npt.NDArray[np.float64]
I64 = npt.NDArray[np.int64]
Records = npt.NDArray[np.void]


@dataclass(frozen=True)
class MidSeries:
    """Mid price after every tape row (NaN when one side is empty)."""

    ts: I64
    mid: F64

    def at(self, t_ns: npt.ArrayLike) -> F64:
        """Mid prevailing strictly before each time (the last update with ts < t)."""
        t = np.asarray(t_ns, dtype=np.int64)
        i = np.searchsorted(self.ts, t, side="left") - 1
        out = np.full(t.shape, np.nan)
        ok = i >= 0
        out[ok] = self.mid[i[ok]]
        return out


def mid_series(tape: Records) -> MidSeries:
    bid = tape["bid"].astype(float)
    ask = tape["ask"].astype(float)
    ok = (bid > 0) & (ask > 0) & (ask > bid)
    mid = np.where(ok, (bid + ask) / 2.0 / PRICE_SCALE, np.nan)
    return MidSeries(ts=tape["ts"].astype(np.int64), mid=mid)


def regular(tape: Records) -> Records:
    out: Records = tape[(tape["flags"] & REGULAR) != 0]
    return out


@dataclass(frozen=True)
class MarketOrders:
    """Aggressive orders reconstructed from executions (one per (ts, side) sweep)."""

    ts: I64
    side: npt.NDArray[np.int8]  # +1 buy (lifts asks), -1 sell (hits bids)
    qty: I64
    depth: F64  # $ distance from pre-trade mid to the worst price reached
    mid_before: F64


def market_orders(tape: Records) -> MarketOrders:
    """Groups visible executions sharing a timestamp and aggressor side into one order.

    The mid before a sweep is taken from the tape row just before the first
    execution of the sweep.
    """
    typ = tape["type"]
    is_exec = ((typ == EXECUTE) | (typ == EXECUTE_PRICE)) & ((tape["flags"] & UNKNOWN_REF) == 0)
    idx = np.flatnonzero(is_exec)
    if len(idx) == 0:
        z = np.zeros(0)
        return MarketOrders(np.zeros(0, np.int64), np.zeros(0, np.int8), np.zeros(0, np.int64), z, z)
    ms = mid_series(tape)
    ts = tape["ts"][idx].astype(np.int64)
    aggr = np.where(tape["side"][idx] == BUY, -1, 1).astype(np.int8)  # resting buy hit => sell
    px = tape["price"][idx].astype(float) / PRICE_SCALE
    qty = tape["qty"][idx].astype(np.int64)
    new = np.ones(len(idx), dtype=bool)
    new[1:] = (ts[1:] != ts[:-1]) | (aggr[1:] != aggr[:-1])
    starts = np.flatnonzero(new)
    grp = np.cumsum(new) - 1
    prev_row = idx[starts] - 1
    mid_before = np.where(prev_row >= 0, ms.mid[np.maximum(prev_row, 0)], np.nan)
    tot = np.bincount(grp, weights=qty).astype(np.int64)
    worst = np.where(
        aggr[starts] > 0,
        np.maximum.reduceat(px, starts),
        np.minimum.reduceat(px, starts),
    )
    depth: F64 = ((worst - mid_before) * aggr[starts]).astype(np.float64)
    return MarketOrders(ts[starts], aggr[starts], tot, depth, mid_before)


@dataclass(frozen=True)
class IntensityFit:
    A: float  # market orders per second reaching the touch-equivalent depth 0
    k: float  # 1/$
    depths: F64
    rates: F64


def calibrate_fill_intensity(mo: MarketOrders, seconds: float, depths: npt.ArrayLike) -> IntensityFit:
    """Fits lambda(delta) = A exp(-k delta) to the rate of market orders whose sweep
    reaches at least delta from the pre-trade mid (both sides pooled, per side rate)."""
    d = np.asarray(depths, dtype=float)
    ok = np.isfinite(mo.depth)
    reach = mo.depth[ok]
    rates = np.array([(reach >= x - 1e-12).sum() for x in d]) / seconds / 2.0
    use = rates > 0
    slope, intercept = np.polyfit(d[use], np.log(rates[use]), 1)
    return IntensityFit(A=float(np.exp(intercept)), k=float(-slope), depths=d, rates=rates)


def realized_sigma(ms: MidSeries, t0_ns: int, t1_ns: int, step_ns: int = 1_000_000_000) -> float:
    """Volatility of the mid in $/sqrt(s) from `step_ns`-sampled increments."""
    grid = np.arange(t0_ns, t1_ns, step_ns)
    m = ms.at(grid)
    dm = np.diff(m[np.isfinite(m)])
    return float(np.sqrt(np.mean(dm**2) / (step_ns / 1e9)))


@dataclass(frozen=True)
class PnLAttribution:
    total: float
    spread_capture: float  # sum over fills of (mid - price) * signed qty
    inventory: float  # mark-to-market of held inventory as the mid moved
    rebates: float
    liquidation_cost: float
    n_fills: int
    volume: int


def attribute_pnl(res: BacktestResult) -> PnLAttribution:
    f = res.fills
    sgn = np.where(f["side"] == BUY, 1.0, -1.0)
    px = f["price"].astype(float) / PRICE_SCALE
    q = f["qty"].astype(float)
    spread = float(np.sum((f["mid"] - px) * sgn * q))
    inventory = res.pnl - spread - res.rebates + res.liquidation_cost
    return PnLAttribution(
        total=res.pnl,
        spread_capture=spread,
        inventory=inventory,
        rebates=res.rebates,
        liquidation_cost=res.liquidation_cost,
        n_fills=len(f),
        volume=res.volume,
    )


def markouts(res: BacktestResult, ms: MidSeries, horizons_s: npt.ArrayLike) -> F64:
    """Mean $ per share of (mid(t+h) - fill price) * side: positive means the fill
    was followed by a favourable move; the decay from h=0 measures adverse selection."""
    f = res.fills
    if len(f) == 0:
        return np.full(np.asarray(horizons_s).shape, np.nan)
    sgn = np.where(f["side"] == BUY, 1.0, -1.0)
    px = f["price"].astype(float) / PRICE_SCALE
    out = []
    for h in np.asarray(horizons_s, dtype=float):
        m = ms.at(f["ts"].astype(np.int64) + int(h * 1e9) + 1)
        w = f["qty"].astype(float)
        ok = np.isfinite(m)
        out.append(float(np.sum(((m - px) * sgn * w)[ok]) / np.sum(w[ok])))
    return np.array(out)


@dataclass(frozen=True)
class QueueFillCurve:
    ahead_bins: F64  # left edges, shares
    fill_prob: F64
    count: I64


def queue_fill_probability(tape: Records, bins: npt.ArrayLike) -> QueueFillCurve:
    """Empirical P(an order added at the best price trades at least once) as a
    function of the visible shares already queued ahead of it on arrival.

    Orders that are later replaced are counted as not filled under their
    original id (the replacement loses priority), which slightly biases the
    curve down."""
    typ = tape["type"]
    add = (typ == ADD) & ((tape["flags"] & 1) != 0) & ((tape["flags"] & REGULAR) != 0)
    ids = tape["id"][add]
    ahead = tape["ahead"][add].astype(float)
    ex = ((typ == EXECUTE) | (typ == EXECUTE_PRICE)) & ((tape["flags"] & UNKNOWN_REF) == 0)
    filled = np.isin(ids, np.unique(tape["id"][ex]))
    b = np.asarray(bins, dtype=float)
    which = np.digitize(ahead, b) - 1
    prob = np.full(len(b), np.nan)
    cnt = np.zeros(len(b), dtype=np.int64)
    for i in range(len(b)):
        sel = which == i
        cnt[i] = int(sel.sum())
        if cnt[i] > 0:
            prob[i] = float(filled[sel].mean())
    return QueueFillCurve(ahead_bins=b, fill_prob=prob, count=cnt)
