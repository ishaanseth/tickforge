"""tickforge: L3 market microstructure engine with a C++20 core."""

from __future__ import annotations

from . import analysis, execution, hawkes, quoting
from ._dtypes import EVENT_DTYPE, FILL_DTYPE, MARK_DTYPE, QM_FILL_DTYPE, QM_MARK_DTYPE, SLICE_DTYPE, TAPE_DTYPE
from .core import (
    BacktestConfig,
    BacktestResult,
    Policy,
    QueueMakerConfig,
    QueueMakerResult,
    SyntheticMarket,
    as_events,
    book_snapshots,
    parse_itch,
    read_events,
    replay,
    run_backtest,
    run_queue_maker,
    run_schedule,
    write_events,
)
from .flow import FLOW_NAMES, FlowParams, default_flow

__all__ = [
    "EVENT_DTYPE",
    "FILL_DTYPE",
    "FLOW_NAMES",
    "MARK_DTYPE",
    "QM_FILL_DTYPE",
    "QM_MARK_DTYPE",
    "SLICE_DTYPE",
    "TAPE_DTYPE",
    "BacktestConfig",
    "BacktestResult",
    "FlowParams",
    "Policy",
    "QueueMakerConfig",
    "QueueMakerResult",
    "SyntheticMarket",
    "analysis",
    "as_events",
    "book_snapshots",
    "default_flow",
    "execution",
    "hawkes",
    "parse_itch",
    "quoting",
    "read_events",
    "replay",
    "run_backtest",
    "run_queue_maker",
    "run_schedule",
    "write_events",
]
__version__ = "0.1.0"
