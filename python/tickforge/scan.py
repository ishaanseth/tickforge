"""Readers for the files `tf_scan` writes for one full ITCH day.

`tf_scan` (cpp/tools/tf_scan.cpp) keeps every stock's book and writes:

- ``directory.csv``: one row per stock (locate, symbol, market, ETP flag, volume)
- ``noii.bin``: every Net Order Imbalance Indicator message
- ``noii_book.bin``: the top 3 levels 1 ms and 100 ms after each NOII message with
  a buy or sell imbalance of at least 500 shares
- ``cross.bin``: every cross print with the continuous top of book just before it
- ``snap_slow.bin`` / ``snap_fast.bin``: top of book and cumulative flow every
  1 s / 100 ms from 9:30 to 16:00 for the symbols in ``scripts/universe``

Prices are in 1e-4 dollars and times in nanoseconds since midnight, as in ITCH.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt

SEC = 1_000_000_000


def hms(h: int, m: int, s: float = 0.0) -> int:
    """Nanoseconds since midnight."""
    return round(((h * 60 + m) * 60 + s) * SEC)


_TOP = [(k, "<i8", (3,)) for k in ("bid", "bsz", "ask", "asz")]

NOII_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("locate", "<u2"),
        ("dir", "S1"),
        ("cross_type", "S1"),
        ("pvi", "S1"),
        ("pad", "S3"),
        ("paired", "<i8"),
        ("imbalance", "<i8"),
        ("far", "<i8"),
        ("near", "<i8"),
        ("ref", "<i8"),
    ]
)
NOII_BOOK_DTYPE = np.dtype([("idx", "<u4"), ("pad", "<u4"), ("lat1", _TOP), ("lat2", _TOP)])
CROSS_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("locate", "<u2"),
        ("type", "S1"),
        ("pad", "S5"),
        ("shares", "<i8"),
        ("price", "<i8"),
        ("bid", "<i8"),
        ("bsz", "<i8"),
        ("ask", "<i8"),
        ("asz", "<i8"),
    ]
)
SNAP_DTYPE = np.dtype(
    [
        ("ts", "<i8"),
        ("locate", "<u2"),
        ("pad", "S6"),
        ("bid", "<i8"),
        ("bsz", "<i8"),
        ("ask", "<i8"),
        ("asz", "<i8"),
        ("volume", "<i8"),
        ("signed_vol", "<i8"),
        ("ofi", "<i8"),
        ("trades", "<i8"),
    ]
)
for _dt, _size in ((NOII_DTYPE, 56), (NOII_BOOK_DTYPE, 200), (CROSS_DTYPE, 64), (SNAP_DTYPE, 80)):
    assert _dt.itemsize == _size, "record layout differs from tf_scan"


@dataclass
class Directory:
    locate: npt.NDArray[np.int64]
    symbol: list[str]
    market: list[str]
    etp: list[str]
    volume: npt.NDArray[np.int64]

    def symbol_of(self) -> dict[int, str]:
        return dict(zip(self.locate.tolist(), self.symbol, strict=True))

    def locate_of(self) -> dict[str, int]:
        return dict(zip(self.symbol, self.locate.tolist(), strict=True))


def read_directory(day_dir: Path) -> Directory:
    loc, sym, mkt, etp, vol = [], [], [], [], []
    with open(day_dir / "directory.csv", newline="") as f:
        for row in csv.DictReader(f):
            loc.append(int(row["locate"]))
            sym.append(row["symbol"])
            mkt.append(row["market"])
            etp.append(row["etp"])
            vol.append(int(row["volume"]) + int(row["hidden"]))
    return Directory(np.array(loc), sym, mkt, etp, np.array(vol))


def read(day_dir: Path, name: str, dtype: np.dtype) -> npt.NDArray[np.void]:
    return np.fromfile(day_dir / name, dtype=dtype)


@dataclass
class Snapshots:
    """Top of book on a regular grid: arrays shaped (times, symbols)."""

    ts: npt.NDArray[np.int64]
    symbols: list[str]
    bid: npt.NDArray[np.float64]  # dollars, NaN where one side is empty
    ask: npt.NDArray[np.float64]
    bsz: npt.NDArray[np.int64]
    asz: npt.NDArray[np.int64]
    volume: npt.NDArray[np.int64]
    signed_vol: npt.NDArray[np.int64]
    ofi: npt.NDArray[np.int64]

    @property
    def mid(self) -> npt.NDArray[np.float64]:
        return 0.5 * (self.bid + self.ask)

    def column(self, symbol: str) -> int:
        return self.symbols.index(symbol)


def read_snapshots(day_dir: Path, which: str = "slow") -> Snapshots:
    raw = read(day_dir, f"snap_{which}.bin", SNAP_DTYPE)
    sym_of = read_directory(day_dir).symbol_of()
    locs = list(dict.fromkeys(raw["locate"].tolist()))
    n = len(locs)
    raw = raw[: (len(raw) // n) * n].reshape(-1, n)
    assert (raw["locate"] == raw["locate"][0]).all(), "snapshot rows out of order"

    def px(a: npt.NDArray[np.int64]) -> npt.NDArray[np.float64]:
        out = a.astype(np.float64) / 1e4
        out[a <= 0] = np.nan
        return out

    bid, ask = px(raw["bid"]), px(raw["ask"])
    crossed = ~(bid < ask)
    bid[crossed] = np.nan
    ask[crossed] = np.nan
    return Snapshots(
        ts=raw["ts"][:, 0].copy(),
        symbols=[sym_of[int(x)] for x in locs],
        bid=bid,
        ask=ask,
        bsz=raw["bsz"].copy(),
        asz=raw["asz"].copy(),
        volume=raw["volume"].copy(),
        signed_vol=raw["signed_vol"].copy(),
        ofi=raw["ofi"].copy(),
    )
