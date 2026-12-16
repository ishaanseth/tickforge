"""Mid-price direction forecasting datasets on a clock grid.

Row t of a dataset uses only the book at ts[t] (after every event with ts < ts[t])
and flows over intervals that end at ts[t]; the label is the sign of
mid[t + h] - mid[t] (down, flat, up -> 0, 1, 2). Nothing at or after ts[t]
leaks into the features, and `make_dataset` drops rows whose label window would
run past the end of the grid.

The benchmark (scripts/forecast_benchmark.py) trains on one day and tests on
another, following the setup of LOBCAST (Prata et al. 2023) and the finding of
Wang (2025), on crypto order books, that simple models with good inputs match deep LOB models out of
sample.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from .microstructure import TICK, GridBook

F64 = npt.NDArray[np.float64]
I64 = npt.NDArray[np.int64]
DOWN, FLAT, UP = 0, 1, 2


@dataclass(frozen=True)
class Dataset:
    X: F64  # (n, features)
    y: I64  # (n,)
    rows: I64  # grid row of each sample
    names: list[str]

    def subset(self, cols: list[str]) -> F64:
        idx = [self.names.index(c) for c in cols]
        out: F64 = self.X[:, idx]
        return out


def _lagged_sum(x: F64, k: int) -> F64:
    """Sum of x over the k rows ending at each row (inclusive)."""
    c = np.cumsum(np.concatenate([np.zeros((1, *x.shape[1:])), x]), axis=0)
    out: F64 = c[k:] - c[:-k]
    pad = np.full((k - 1, *x.shape[1:]), np.nan)
    return np.concatenate([pad, out])


def labels(gb: GridBook, horizon: int, tick: float = TICK) -> F64:
    mid = gb.mid
    d = np.full(len(mid), np.nan)
    d[:-horizon] = (mid[horizon:] - mid[:-horizon]) / tick
    out = np.where(np.isfinite(d), np.sign(d) + 1, np.nan)
    return out


def make_dataset(gb: GridBook, horizon: int, lags: tuple[int, ...] = (1, 5, 20, 60), levels: int = 5) -> Dataset:
    L = min(levels, gb.levels)
    mid = gb.mid
    cols: list[F64] = []
    names: list[str] = []

    def add(name: str, v: F64) -> None:
        cols.append(np.asarray(v, dtype=np.float64))
        names.append(name)

    add("spread_ticks", gb.spread / TICK)
    for lvl in range(L):
        add(f"imb_{lvl + 1}", gb.imbalance(lvl))
    cb = np.cumsum(gb.bid_sz[:, :L], axis=1)
    ca = np.cumsum(gb.ask_sz[:, :L], axis=1)
    add(f"imb_cum_{L}", np.where(cb[:, -1] + ca[:, -1] > 0, cb[:, -1] / np.maximum(cb[:, -1] + ca[:, -1], 1), 0.5))
    add("log_depth_1", np.log1p(gb.bid_sz[:, 0] + gb.ask_sz[:, 0]))
    # Normalise OFI by the running mean depth up to each row (a full-day mean would
    # leak the rest of the day into early rows).
    d = (gb.bid_sz[:, :L] + gb.ask_sz[:, :L]) / 2
    depth = np.cumsum(d, axis=0) / np.arange(1, len(d) + 1)[:, None]
    ofi = gb.ofi[:, :L] / np.where(depth > 0, depth, 1.0)
    tv = gb.buy_volume - gb.sell_volume
    ret = np.nan_to_num(np.concatenate([[0.0], np.diff(mid) / TICK]))  # a NaN would poison every cumsum
    for k in lags:
        o = _lagged_sum(ofi, k)
        add(f"ofi1_{k}", o[:, 0])
        add(f"ofi_int_{k}", o.mean(axis=1))
        vol = _lagged_sum((gb.buy_volume + gb.sell_volume)[:, None], k)[:, 0]
        add(f"trade_imb_{k}", _lagged_sum(tv[:, None], k)[:, 0] / np.maximum(vol, 1))
        add(f"ret_{k}", _lagged_sum(ret[:, None], k)[:, 0])
        add(f"events_{k}", np.log1p(_lagged_sum(gb.events[:, None], k)[:, 0]))
    X = np.column_stack(cols)
    y = labels(gb, horizon)
    ok = np.all(np.isfinite(X), axis=1) & np.isfinite(y)
    rows = np.flatnonzero(ok)
    return Dataset(X[ok], y[ok].astype(np.int64), rows.astype(np.int64), names)


def lob_tensor(gb: GridBook, levels: int = 10) -> F64:
    """Per-row raw book features for sequence models: prices relative to mid in
    ticks and log sizes, ordered [ask_px, ask_sz, bid_px, bid_sz] per level (40 for 10 levels)."""
    mid = gb.mid[:, None]
    L = min(levels, gb.levels)
    ap = np.where(gb.ask_px[:, :L] > 0, (gb.ask_px[:, :L] - mid) / TICK, 0.0)
    bp = np.where(gb.bid_px[:, :L] > 0, (gb.bid_px[:, :L] - mid) / TICK, 0.0)
    a_s = np.log1p(gb.ask_sz[:, :L])
    b_s = np.log1p(gb.bid_sz[:, :L])
    out: F64 = np.stack([ap, a_s, bp, b_s], axis=2).reshape(len(mid), 4 * L)
    return np.nan_to_num(out, nan=0.0)
