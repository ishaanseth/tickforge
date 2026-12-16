"""Typed wrappers over the C++ core that return numpy structured arrays."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from . import _core
from ._dtypes import EVENT_DTYPE, FILL_DTYPE, MARK_DTYPE, QM_FILL_DTYPE, QM_MARK_DTYPE, SLICE_DTYPE, TAPE_DTYPE
from .flow import FlowParams, default_flow

Records = npt.NDArray[np.void]


def _view(buf: npt.NDArray[np.uint8], dtype: np.dtype[Any]) -> Records:
    out: Records = buf.view(dtype)
    return out


def as_events(arr: npt.NDArray[Any]) -> Records:
    """Checks that `arr` is a contiguous array of 48-byte event records."""
    if arr.dtype != EVENT_DTYPE:
        raise TypeError(f"expected EVENT_DTYPE, got {arr.dtype}")
    return np.ascontiguousarray(arr)


def read_events(path: str | Path) -> Records:
    return _view(_core.read_events(str(path)), EVENT_DTYPE)


def write_events(path: str | Path, events: Records) -> None:
    _core.write_events(str(path), as_events(events))


def parse_itch(path: str | Path, symbols: list[str]) -> tuple[dict[str, Records], dict[str, int]]:
    raw, meta = _core.parse_itch(str(path), symbols)
    return {s: _view(b, EVENT_DTYPE) for s, b in raw.items()}, meta


@dataclass(frozen=True)
class SyntheticMarket:
    """Placement rules for the Hawkes-driven synthetic L3 market (see synthetic.hpp)."""

    flow: FlowParams = field(default_factory=default_flow)
    horizon_s: float = 600.0
    seed: int = 1
    start_mid: float = 100.0
    init_levels: int = 10
    init_level_qty: int = 500
    lot: int = 100
    p_improve: float = 0.4
    depth_geom_p: float = 0.55
    lo_size_geom_p: float = 0.5
    mo_size_geom_p: float = 0.6
    partial_cancel_p: float = 0.2
    cancel_window_levels: int = 5

    def generate(self) -> Records:
        b = _core.generate_synthetic(
            self.flow.mu,
            self.flow.alpha.ravel(),
            self.flow.beta.ravel(),
            horizon_s=self.horizon_s,
            seed=self.seed,
            start_mid=self.start_mid,
            init_levels=self.init_levels,
            init_level_qty=self.init_level_qty,
            lot=self.lot,
            p_improve=self.p_improve,
            depth_geom_p=self.depth_geom_p,
            lo_size_geom_p=self.lo_size_geom_p,
            mo_size_geom_p=self.mo_size_geom_p,
            partial_cancel_p=self.partial_cancel_p,
            cancel_window_levels=self.cancel_window_levels,
        )
        return _view(b, EVENT_DTYPE)


def replay(events: Records, tape: bool = True) -> tuple[dict[str, int | bool], Records]:
    stats, rows = _core.replay(as_events(events), tape)
    return stats, _view(rows, TAPE_DTYPE)


def book_snapshots(events: Records, grid_ns: npt.ArrayLike, levels: int = 5) -> npt.NDArray[np.int64]:
    """Top-of-book snapshots strictly before each grid time; shape (m, 4*levels)."""
    grid = np.ascontiguousarray(grid_ns, dtype=np.int64)
    return _core.book_snapshots(as_events(events), grid, levels)


def run_schedule(events: Records, side: int, times_ns: npt.ArrayLike, qty: npt.ArrayLike) -> Records:
    t = np.ascontiguousarray(times_ns, dtype=np.int64)
    q = np.ascontiguousarray(qty, dtype=np.int64)
    return _view(_core.run_schedule(as_events(events), side, t, q), SLICE_DTYPE)


class Policy(IntEnum):
    SYMMETRIC = 0
    AVELLANEDA_STOIKOV = 1
    GLFT = 2
    MICRO_PRICE = 3  # GLFT offsets around mid + micro-price adjustment (see microstructure.MicroPrice)


@dataclass(frozen=True)
class BacktestConfig:
    start_ns: int
    end_ns: int
    policy: Policy = Policy.SYMMETRIC
    requote_ns: int = 100_000_000
    latency_ns: int = 100_000
    gamma: float = 0.1
    k: float = 100.0
    A: float = 1.0
    half_spread: float = 0.01
    sigma_init: float = 0.01
    sigma_halflife_s: float = 300.0
    order_size: int = 100
    max_inventory_lots: int = 10
    maker_rebate: float = 0.0
    taker_fee: float = 0.003
    liquidate_at_end: bool = True
    # MICRO_PRICE only: $ adjustment per (spread state, imbalance bucket), spread-major.
    fair_adj: tuple[float, ...] = ()
    imb_bins: int = 0
    spread_states: int = 0
    # Pull the quote on the side the fair value moved away from when |adj| >= this ($);
    # 0 disables the filter.
    adverse_threshold: float = 0.0


@dataclass(frozen=True)
class BacktestResult:
    fills: Records
    marks: Records
    cash: float
    rebates: float
    fees: float
    liquidation_cost: float
    final_inventory: int
    final_mid: float
    volume: int
    pnl: float


def run_backtest(events: Records, cfg: BacktestConfig) -> BacktestResult:
    d = _core.run_backtest(
        as_events(events),
        cfg.start_ns,
        cfg.end_ns,
        policy=int(cfg.policy),
        requote_ns=cfg.requote_ns,
        latency_ns=cfg.latency_ns,
        gamma=cfg.gamma,
        k=cfg.k,
        A=cfg.A,
        half_spread=cfg.half_spread,
        sigma_init=cfg.sigma_init,
        sigma_halflife_s=cfg.sigma_halflife_s,
        order_size=cfg.order_size,
        max_inventory_lots=cfg.max_inventory_lots,
        maker_rebate=cfg.maker_rebate,
        taker_fee=cfg.taker_fee,
        liquidate_at_end=cfg.liquidate_at_end,
        fair_adj=np.asarray(cfg.fair_adj, dtype=np.float64),
        imb_bins=cfg.imb_bins,
        spread_states=cfg.spread_states,
        adverse_threshold=cfg.adverse_threshold,
    )
    return BacktestResult(
        fills=_view(d["fills"], FILL_DTYPE),
        marks=_view(d["marks"], MARK_DTYPE),
        cash=float(d["cash"]),
        rebates=float(d["rebates"]),
        fees=float(d["fees"]),
        liquidation_cost=float(d["liquidation_cost"]),
        final_inventory=int(d["final_inventory"]),
        final_mid=float(d["final_mid"]),
        volume=int(d["volume"]),
        pnl=float(d["pnl"]),
    )


@dataclass(frozen=True)
class QueueMakerConfig:
    """Event-driven queue-aware maker; see cpp/include/tickforge/queue_maker.hpp."""

    start_ns: int
    end_ns: int
    latency_ns: int = 100_000
    order_size: int = 100
    max_inventory_lots: int = 5
    levels: int = 1
    max_spread_ticks: int = 1
    join_imb: float = 0.0
    keep_imb: float = 0.0
    inv_skew: float = 0.0
    max_join_queue: int = 0
    guard_ahead: int = 0
    guard_behind: int = 0
    maker_rebate: float = 0.0
    taker_fee: float = 0.003
    sec_fee_rate: float = 0.0
    taf_per_share: float = 0.0
    liquidate_at_end: bool = True
    mark_every_ns: int = 60_000_000_000


@dataclass(frozen=True)
class QueueMakerResult:
    fills: Records
    marks: Records
    cash: float
    rebates: float
    fees: float
    liquidation_cost: float
    final_inventory: int
    final_mid: float
    volume: int
    orders: int
    cancels: int
    pnl: float


def run_queue_maker(events: Records, cfg: QueueMakerConfig) -> QueueMakerResult:
    d = _core.run_queue_maker(
        as_events(events),
        cfg.start_ns,
        cfg.end_ns,
        latency_ns=cfg.latency_ns,
        order_size=cfg.order_size,
        max_inventory_lots=cfg.max_inventory_lots,
        levels=cfg.levels,
        max_spread_ticks=cfg.max_spread_ticks,
        join_imb=cfg.join_imb,
        keep_imb=cfg.keep_imb,
        inv_skew=cfg.inv_skew,
        max_join_queue=cfg.max_join_queue,
        guard_ahead=cfg.guard_ahead,
        guard_behind=cfg.guard_behind,
        maker_rebate=cfg.maker_rebate,
        taker_fee=cfg.taker_fee,
        sec_fee_rate=cfg.sec_fee_rate,
        taf_per_share=cfg.taf_per_share,
        liquidate_at_end=cfg.liquidate_at_end,
        mark_every_ns=cfg.mark_every_ns,
    )
    return QueueMakerResult(
        fills=_view(d["fills"], QM_FILL_DTYPE),
        marks=_view(d["marks"], QM_MARK_DTYPE),
        cash=float(d["cash"]),
        rebates=float(d["rebates"]),
        fees=float(d["fees"]),
        liquidation_cost=float(d["liquidation_cost"]),
        final_inventory=int(d["final_inventory"]),
        final_mid=float(d["final_mid"]),
        volume=int(d["volume"]),
        orders=int(d["orders"]),
        cancels=int(d["cancels"]),
        pnl=float(d["pnl"]),
    )
