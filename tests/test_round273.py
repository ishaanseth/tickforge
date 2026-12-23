"""Round 273: the lottery-call share, its z-score, and the timing of the weekly Nifty position."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "round3"))
import r273


def _old_file() -> pd.DataFrame:
    rows = [
        # INSTRUMENT, SYMBOL, EXPIRY_DT, STRIKE_PR, OPTION_TYP, CLOSE, CONTRACTS, VAL_INLAKH (notional, lakh)
        ("FUTSTK", "AAA", "29-Feb-2024", "0", "XX", "100", "10", "1"),
        ("FUTSTK", "AAA", "28-Mar-2024", "0", "XX", "101", "10", "1"),
        ("OPTSTK", "AAA", "29-Feb-2024", "115", "CE", "0.5", "4", str(115.5 * 1000 / 1e5)),  # lottery
        ("OPTSTK", "AAA", "29-Feb-2024", "105", "CE", "0.5", "4", str(105.5 * 1000 / 1e5)),  # not far enough
        ("OPTSTK", "AAA", "29-Feb-2024", "115", "CE", "2.0", "4", str(117.0 * 1000 / 1e5)),  # too dear
        ("OPTSTK", "AAA", "29-Feb-2024", "80", "PE", "0.5", "4", str(80.5 * 1000 / 1e5)),  # a put
        ("OPTSTK", "AAA", "29-Feb-2024", "120", "CE", "0.4", "0", "0"),  # not traded
        ("OPTSTK", "BBB", "29-Feb-2024", "500", "CE", "0.1", "4", "1"),  # no future that day
        ("OPTIDX", "NIFTY", "29-Feb-2024", "30000", "CE", "0.1", "4", "1"),  # index option
    ]
    cols = ["INSTRUMENT", "SYMBOL", "EXPIRY_DT", "STRIKE_PR", "OPTION_TYP", "CLOSE", "CONTRACTS", "VAL_INLAKH"]
    return pd.DataFrame(rows, columns=cols)


def test_day_sums_old_format() -> None:
    hot, total = r273.day_sums(r273.normalise(_old_file()))
    # each row traded 1000 shares, so premium turnover is 1000 x close
    assert np.isclose(hot, 500.0)
    assert np.isclose(total, 500.0 + 500.0 + 2000.0 + 500.0)


def test_new_format_matches_old() -> None:
    old = _old_file()
    new = pd.DataFrame({
        "FinInstrmTp": old["INSTRUMENT"].map({"FUTSTK": "STF", "OPTSTK": "STO", "OPTIDX": "IDO"}),
        "TckrSymb": old["SYMBOL"],
        "XpryDt": pd.to_datetime(old["EXPIRY_DT"], format="%d-%b-%Y").dt.strftime("%Y-%m-%d"),
        "StrkPric": old["STRIKE_PR"], "OptnTp": old["OPTION_TYP"], "ClsPric": old["CLOSE"],
        "TtlTradgVol": old["CONTRACTS"], "TtlTrfVal": (old["VAL_INLAKH"].astype(float) * 1e5).astype(str),
    })  # fmt: skip
    assert np.allclose(r273.day_sums(r273.normalise(new)), r273.day_sums(r273.normalise(old)))


def test_weekly_share_and_z() -> None:
    dates = np.array([20240101, 20240102, 20240103, 20240104, 20240105, 20240108, 20240109, 20240110, 20240111])
    sums = {20240101: (1.0, 10.0), 20240102: (1.0, 10.0), 20240103: (2.0, 10.0), 20240108: (1.0, 10.0)}
    ends, share = r273.weekly_shares(dates, sums)
    assert list(ends) == [4, 8]
    assert np.isclose(share[0], 4.0 / 30.0)
    assert np.isnan(share[1])  # one file in a four-day week
    s = np.r_[np.full(30, 0.1) + 0.01 * np.tile([1.0, -1.0], 15), 0.2]
    z = r273.zscores(s)
    assert np.all(np.isnan(z[:26]))
    assert z[-1] > 1
    assert list(r273.signals(np.array([2.0, -2.0, 0.5, np.nan]), "contrarian")) == [-1.0, 1.0, 0.0, 0.0]
    assert list(r273.signals(np.array([2.0, -2.0]), "follow")) == [1.0, -1.0]


def test_positions_start_two_days_after_the_reading() -> None:
    ends = np.array([4, 9, 14])
    z = np.array([np.nan, 2.0, -2.0])
    sig = r273.signals(z, "contrarian")
    w = r273.positions(17, ends, z, sig)
    assert np.all(np.isnan(w[:11]))  # first reading at close 9, traded at close 10, held from day 11
    assert list(w[11:16]) == [-1.0] * 5  # until the close of 15, the day after the next reading
    assert list(w[16:]) == [1.0]
