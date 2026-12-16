from typing import Any

import numpy as np
import numpy.typing as npt

PRICE_SCALE: int
OPEN_NS: int
CLOSE_NS: int
EVENT_SIZE: int
TAPE_SIZE: int
FILL_SIZE: int
MARK_SIZE: int
QM_FILL_SIZE: int
QM_MARK_SIZE: int
SLICE_SIZE: int

Bytes = npt.NDArray[np.uint8]
F64 = npt.ArrayLike
I64 = npt.ArrayLike

def read_events(path: str) -> Bytes: ...
def write_events(path: str, events: npt.NDArray[Any]) -> None: ...
def parse_itch(path: str, symbols: list[str]) -> tuple[dict[str, Bytes], dict[str, int]]: ...
def generate_synthetic(
    mu: F64,
    alpha: F64,
    beta: F64,
    horizon_s: float = ...,
    seed: int = ...,
    start_mid: float = ...,
    init_levels: int = ...,
    init_level_qty: int = ...,
    lot: int = ...,
    p_improve: float = ...,
    depth_geom_p: float = ...,
    lo_size_geom_p: float = ...,
    mo_size_geom_p: float = ...,
    partial_cancel_p: float = ...,
    cancel_window_levels: int = ...,
) -> Bytes: ...
def replay(events: npt.NDArray[Any], tape: bool = ...) -> tuple[dict[str, int | bool], Bytes]: ...
def book_snapshots(events: npt.NDArray[Any], grid: I64, levels: int = ...) -> npt.NDArray[np.int64]: ...
def run_schedule(events: npt.NDArray[Any], side: int, times: I64, qty: I64) -> Bytes: ...
def run_backtest(
    events: npt.NDArray[Any],
    start_ns: int,
    end_ns: int,
    policy: int = ...,
    requote_ns: int = ...,
    latency_ns: int = ...,
    gamma: float = ...,
    k: float = ...,
    A: float = ...,
    half_spread: float = ...,
    sigma_init: float = ...,
    sigma_halflife_s: float = ...,
    order_size: int = ...,
    max_inventory_lots: int = ...,
    maker_rebate: float = ...,
    taker_fee: float = ...,
    liquidate_at_end: bool = ...,
    fair_adj: F64 = ...,
    imb_bins: int = ...,
    spread_states: int = ...,
    adverse_threshold: float = ...,
) -> dict[str, Any]: ...
def run_queue_maker(
    events: npt.NDArray[Any],
    start_ns: int,
    end_ns: int,
    latency_ns: int = ...,
    order_size: int = ...,
    max_inventory_lots: int = ...,
    levels: int = ...,
    max_spread_ticks: int = ...,
    join_imb: float = ...,
    keep_imb: float = ...,
    inv_skew: float = ...,
    max_join_queue: int = ...,
    guard_ahead: int = ...,
    guard_behind: int = ...,
    maker_rebate: float = ...,
    taker_fee: float = ...,
    sec_fee_rate: float = ...,
    taf_per_share: float = ...,
    liquidate_at_end: bool = ...,
    mark_every_ns: int = ...,
) -> dict[str, Any]: ...
def hawkes_loglik(
    mu: F64, alpha: F64, beta: F64, times: F64, marks: npt.ArrayLike, T: float, grad: bool = ...
) -> tuple[float, npt.NDArray[np.float64]]: ...
def hawkes_loglik_bruteforce(mu: F64, alpha: F64, beta: F64, times: F64, marks: npt.ArrayLike, T: float) -> float: ...
def hawkes_simulate(
    mu: F64, alpha: F64, beta: F64, T: float, seed: int = ...
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.int32]]: ...
def hawkes_compensator_increments(
    mu: F64, alpha: F64, beta: F64, times: F64, marks: npt.ArrayLike
) -> npt.NDArray[np.float64]: ...
def hawkes_intensities(mu: F64, alpha: F64, beta: F64, times: F64, marks: npt.ArrayLike) -> npt.NDArray[np.float64]: ...
def quote_as(q: float, sigma: float, gamma: float, k: float, tau: float) -> tuple[float, float]: ...
def quote_glft(q: float, sigma: float, gamma: float, k: float, A: float) -> tuple[float, float]: ...

class MatchingEngine:
    def __init__(self, reserve_orders: int = ...) -> None: ...
    def submit_limit(self, id: int, side: int, price: int, qty: int) -> tuple[int, list[tuple[int, int, int]]]: ...
    def submit_market(self, id: int, side: int, qty: int) -> int: ...
    def cancel(self, id: int, qty: int) -> int: ...
    def remove(self, id: int) -> int: ...
    def best_bid(self) -> int | None: ...
    def best_ask(self) -> int | None: ...
    def order_count(self) -> int: ...
    def depth(self, side: int, levels: int = ...) -> list[tuple[int, int, int]]: ...

def grid_features(events: npt.NDArray[Any], grid: I64, levels: int = ...) -> dict[str, npt.NDArray[Any]]: ...
def sumexp_loglik(
    betas: F64, mu: F64, alpha: F64, times: F64, marks: I64, T: float, grad: bool = ...
) -> tuple[float, npt.NDArray[np.float64]]: ...
def sumexp_loglik_bruteforce(betas: F64, mu: F64, alpha: F64, times: F64, marks: I64, T: float) -> float: ...
def sumexp_simulate(
    betas: F64, mu: F64, alpha: F64, T: float, seed: int = ...
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.int64]]: ...
def sumexp_compensator_increments(
    betas: F64, mu: F64, alpha: F64, times: F64, marks: I64
) -> npt.NDArray[np.float64]: ...
def qr_simulate(
    bins: int,
    bin_shares: float,
    rates: F64,
    sizes: I64,
    size_offset: I64,
    reinit: I64,
    theta: float,
    tick: float,
    mid0: float,
    T: float,
    step: float,
    seed: int = ...,
    reinit_new: I64 = ...,
    reinit_old: I64 = ...,
) -> dict[str, Any]: ...
