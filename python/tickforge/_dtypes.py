"""numpy structured dtypes mirroring the packed C++ records (see cpp/include)."""

from __future__ import annotations

import numpy as np

EVENT_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("id", "<u8"),
        ("new_id", "<u8"),
        ("price", "<i8"),
        ("qty", "<i8"),
        ("type", "u1"),
        ("side", "u1"),
        ("locate", "<u2"),
        ("pad", "<u4"),
    ]
)

TAPE_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("id", "<u8"),
        ("price", "<i8"),
        ("qty", "<i8"),
        ("bid", "<i8"),
        ("ask", "<i8"),
        ("bid_size", "<i8"),
        ("ask_size", "<i8"),
        ("level_before", "<i8"),
        ("ahead", "<i8"),
        ("seq", "<u8"),
        ("type", "u1"),
        ("side", "u1"),
        ("flags", "u1"),
        ("pad", "V5"),
    ]
)

FILL_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("price", "<i8"),
        ("qty", "<i8"),
        ("inventory_after", "<i8"),
        ("mid", "<f8"),
        ("side", "u1"),
        ("pad", "V7"),
    ]
)

MARK_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("mid", "<f8"),
        ("sigma", "<f8"),
        ("cash", "<f8"),
        ("inventory", "<i8"),
        ("bid", "<i8"),
        ("ask", "<i8"),
    ]
)

QM_FILL_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("price", "<i8"),
        ("qty", "<i8"),
        ("inventory_after", "<i8"),
        ("mid", "<f8"),
        ("mid_1s", "<f8"),
        ("mid_10s", "<f8"),
        ("ahead_at_entry", "<f8"),
        ("side", "u1"),
        ("touch", "u1"),
        ("source", "u1"),
        ("pad", "V5"),
    ]
)

QM_MARK_DTYPE = np.dtype([("ts", "<i8"), ("mid", "<f8"), ("cash", "<f8"), ("inventory", "<i8")])

SLICE_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("requested", "<i8"),
        ("filled", "<i8"),
        ("avg_price", "<f8"),
        ("mid", "<f8"),
        ("best", "<f8"),
        ("levels", "<i4"),
        ("pad", "<i4"),
    ]
)

# Event type codes (ITCH message letters).
ADD, EXECUTE, EXECUTE_PRICE = ord("A"), ord("E"), ord("C")
CANCEL, DELETE, REPLACE = ord("X"), ord("D"), ord("U")
HIDDEN_TRADE, CROSS_TRADE, TRADING_ACTION = ord("P"), ord("Q"), ord("H")
BUY, SELL = 0, 1

# Tape flags.
AT_BEST, AT_FRONT, UNKNOWN_REF, REGULAR = 1, 2, 4, 8
CROSSED_AFTER, REPLACE_OUT, REPLACE_IN = 16, 32, 64

PRICE_SCALE = 10_000
OPEN_NS = (9 * 3600 + 30 * 60) * 1_000_000_000
CLOSE_NS = 16 * 3600 * 1_000_000_000
