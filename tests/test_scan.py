"""tf_scan end to end on a tiny hand-made ITCH day, plus the round-2 helpers."""

from __future__ import annotations

import gzip
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from tickforge import costs, scan

ROOT = Path(__file__).resolve().parents[1]
TF_SCAN = ROOT / "build" / "tf_scan"
sys.path.insert(0, str(ROOT / "scripts" / "round2"))


def _hdr(t: str, locate: int, ts: int) -> bytes:
    return t.encode() + struct.pack(">HH", locate, 0) + ts.to_bytes(6, "big")


def _sym(s: str) -> bytes:
    return s.ljust(8).encode()


def directory(locate: int, ts: int, sym: str) -> bytes:
    m = (
        _hdr("R", locate, ts)
        + _sym(sym)
        + b"QN"
        + struct.pack(">I", 100)
        + b"NC  P"  # round lots only, issue class, subtype, authenticity
        + b"N 1N"  # short sale threshold, IPO flag, LULD tier, ETP flag
        + struct.pack(">I", 0)
        + b"N"
    )
    assert len(m) == 39
    return m


def add(locate: int, ts: int, ref: int, side: str, qty: int, sym: str, px: int) -> bytes:
    return _hdr("A", locate, ts) + struct.pack(">QcI", ref, side.encode(), qty) + _sym(sym) + struct.pack(">I", px)


def execute(locate: int, ts: int, ref: int, qty: int) -> bytes:
    return _hdr("E", locate, ts) + struct.pack(">QIQ", ref, qty, 1)


def noii(
    locate: int, ts: int, sym: str, paired: int, imb: int, d: str, far: int, near: int, ref: int, ct: str
) -> bytes:
    return (
        _hdr("I", locate, ts)
        + struct.pack(">QQc", paired, imb, d.encode())
        + _sym(sym)
        + struct.pack(">III", far, near, ref)
        + ct.encode()
        + b"L"
    )


def cross(locate: int, ts: int, sym: str, qty: int, px: int, ct: str) -> bytes:
    return _hdr("Q", locate, ts) + struct.pack(">Q", qty) + _sym(sym) + struct.pack(">IQ", px, 1) + ct.encode()


def write_day(path: Path, msgs: list[bytes]) -> None:
    with gzip.open(path, "wb") as f:
        for m in msgs:
            f.write(struct.pack(">H", len(m)) + m)


H = scan.hms


@pytest.fixture(scope="module")
def scanned(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if not TF_SCAN.exists():
        pytest.skip("build/tf_scan not built")
    d = tmp_path_factory.mktemp("scan")
    msgs = [
        directory(1, H(4, 0), "AAA"),
        directory(2, H(4, 0), "BBB"),
        add(1, H(9, 0), 1, "B", 300, "AAA", 100_000),  # 10.00 x 10.02
        add(1, H(9, 0), 2, "S", 200, "AAA", 100_200),
        add(1, H(9, 0), 3, "S", 400, "AAA", 100_300),
        add(2, H(9, 0), 4, "B", 100, "BBB", 500_000),
        add(2, H(9, 0), 5, "S", 100, "BBB", 500_100),
        execute(1, H(9, 30, 0.5), 2, 50),  # a buyer lifts 50 at 10.02
        add(1, H(9, 30, 1.5), 6, "B", 100, "AAA", 100_100),  # new best bid 10.01
        noii(1, H(15, 55), "AAA", 10_000, 2_000, "B", 0, 101_000, 100_200, "C"),
        add(1, H(15, 55) + 500_000, 7, "S", 100, "AAA", 100_150),  # before the 1 ms read
        add(1, H(15, 55) + 2_000_000, 8, "S", 100, "AAA", 100_120),  # after it
        noii(2, H(15, 55), "BBB", 100, 100, "S", 0, 0, 0, "C"),  # too small for a book
        cross(1, H(16, 0), "AAA", 12_000, 100_500, "C"),
    ]
    write_day(d / "day.gz", msgs)
    (d / "slow.txt").write_text("AAA BBB\n")
    (d / "fast.txt").write_text("AAA\n")
    subprocess.run(  # noqa: S603
        [str(TF_SCAN), str(d / "day.gz"), str(d / "out"), str(d / "slow.txt"), str(d / "fast.txt")],
        check=True,
        capture_output=True,
    )
    return d / "out"


def test_directory_and_noii(scanned: Path) -> None:
    dr = scan.read_directory(scanned)
    assert dr.etp == ["N", "N"]
    assert dr.locate_of() == {"AAA": 1, "BBB": 2}
    n = scan.read(scanned, "noii.bin", scan.NOII_DTYPE)
    assert len(n) == 2
    assert n["dir"].tolist() == [b"B", b"S"]
    assert n["near"][0] == 101_000
    b = scan.read(scanned, "noii_book.bin", scan.NOII_BOOK_DTYPE)
    assert len(b) == 1
    assert b["idx"][0] == 0  # only the 2,000-share imbalance gets a book
    top = b["lat1"][0]
    assert top["bid"].tolist() == [100_100, 100_000, 0]
    assert top["ask"].tolist() == [100_150, 100_200, 100_300]  # the add at +0.5 ms is in
    assert top["asz"].tolist() == [100, 150, 400]
    assert b["lat2"][0]["ask"][0] == 100_120  # and the one at +2 ms by 100 ms


def test_cross_keeps_book_before(scanned: Path) -> None:
    c = scan.read(scanned, "cross.bin", scan.CROSS_DTYPE)
    assert len(c) == 1
    assert c["price"][0] == 100_500
    assert c["shares"][0] == 12_000
    assert c["bid"][0] == 100_100
    assert c["ask"][0] == 100_120


def test_snapshots(scanned: Path) -> None:
    s = scan.read_snapshots(scanned, "slow")
    assert s.symbols == ["AAA", "BBB"]
    assert len(s.ts) == 23_401
    assert s.ts[0] == H(9, 30)
    a = s.column("AAA")
    assert s.bid[0, a] == 10.00
    assert s.ask[0, a] == 10.02
    assert s.volume[0, a] == 0
    assert s.volume[1, a] == 50  # 9:30:00 is before the trade
    assert s.signed_vol[1, a] == 50  # a resting sell was hit: buyer-initiated
    assert s.bid[2, a] == 10.01
    f = scan.read_snapshots(scanned, "fast")
    assert f.symbols == ["AAA"]
    assert len(f.ts) == 234_001


def test_round2_fees() -> None:
    assert costs.sec_fee_rate_iso("2019-01-30") == 13.00e-6
    assert costs.sec_fee_rate_iso("2020-01-30") == 20.70e-6
    assert costs.sec_fee_rate_iso("2021-07-13") == 5.10e-6
    assert costs.sec_fee_rate_iso("2025-12-08") == 0.0
    assert costs.sec_fee_rate_iso("2026-05-15") == 20.60e-6
    assert costs.taf_per_share("2025-12-08") == 0.0002


def test_leadlag_walk_keeps_one_position() -> None:
    import leadlag

    trig = np.array([0, 1, 2, 5, 6, 20])
    assert leadlag.walk(trig, hold=4).tolist() == [0, 6, 20]  # 0 leaves at 5, 6 at 11


def test_qualify_rule() -> None:
    import common

    daily = np.array([[1.0] * 6 + [-1.0] * 2, [1.0] * 5 + [-1.0] * 3])
    trades = np.full((2, 8), 20)
    assert common.qualify(daily, trades).tolist() == [True, False]
    assert common.qualify(daily, trades - 1).tolist() == [False, False]


def test_auction_trade_math() -> None:
    import auction

    c = auction.Candidates(
        symbol=["X", "Y"],
        side=np.array([1, -1]),
        ts=np.array([0, 0]),
        imbalance=np.array([20_000, 20_000]),
        ratio=np.array([1.0, 1.0]),
        signal={k: np.array([10.10, 9.90]) for k in auction.SIGNALS},
        px=np.array([[10.00, 10.01, 10.02], [10.00, 9.99, 9.98]]),
        qty=np.array([[300, 300, 300], [100, 100, 100]]),
        moc=np.array([False, False]),
        cross_px=np.array([10.05, 9.95]),
        after_px=np.array([9.99 - 0.01, 10.01 + 0.01]),
        final_side=np.array([1, 1]),  # Y's sell imbalance flipped: its buy-back is unfilled
        final_imb=np.array([5_000, 5_000]),
    )
    fees = common_fees("2025-12-08")
    t = auction.trades(c, 500, fees, 0.0016)
    assert t["size"].tolist() == [500, 300]
    vwap_x = (300 * 10.00 + 200 * 10.01) / 500
    assert t["filled"].tolist() == [True, False]
    assert t["pnl"][0] == pytest.approx(500 * (10.05 - vwap_x) - 500 * (0.003 + 0.0016) - 500 * 0.0002)
    vwap_y = (100 * 10.00 + 100 * 9.99 + 100 * 9.98) / 300
    assert t["pnl"][1] == pytest.approx(300 * (vwap_y - 10.02) - 300 * 0.006 - 300 * 0.0002)
    assert t["edge"]["near"][0] == pytest.approx((10.10 - vwap_x) / vwap_x * 1e4)


def common_fees(day: str):  # type: ignore[no-untyped-def]
    import common

    return common.Fees(day)
