"""Round 12: hedged straddles on NSE stock options."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r10  # noqa: E402
import r12  # noqa: E402

from tests.test_round10 import NEW_HEAD, OLD_HEAD, ctx, new_row, old_row  # noqa: E402


def opts(rows: list[tuple[float, int, float, float, int]]) -> np.ndarray:
    """(strike, call, close, settle, traded) with open interest 10."""
    return np.array([[k, c, cl, st, n, 10.0] for k, c, cl, st, n in rows], dtype=np.float64)


def test_parse_keeps_only_options_of_the_period_expiry() -> None:
    text = "\n".join([
        OLD_HEAD,
        old_row("OPTSTK", "A", "26-Jul-2018", 100, "CE", 3, 7, 40),
        old_row("OPTSTK", "A", "30-Aug-2018", 100, "CE", 5, 7, 40),
        old_row("FUTSTK", "A", "26-Jul-2018", 0, "XX", 101, 5, 20),
        old_row("OPTIDX", "NIFTY", "26-Jul-2018", 10000, "PE", 50, 7, 40),
    ])  # fmt: skip
    got = r12.parse12(text, 20180629, 20180726)
    assert list(got) == ["A"]
    assert got["A"].tolist() == [[100, 1, 3, 3, 7, 40]]
    new = "\n".join([NEW_HEAD, new_row("STO", "B", "2025-08-28", "2025-08-26", "1400", "PE", 20, 3, 9)])
    assert r12.parse12(new, 20250801, 20250826)["B"].tolist() == [[1400, 0, 20, 20, 3, 9]]
    assert r12.parse12(new, 20250801, 20250925) == {}


def test_atm_pair_and_exit_values() -> None:
    o = opts([(95, 1, 7, 7, 5), (95, 0, 1, 1, 5), (100, 1, 3, 3, 5), (100, 0, 0, 2, 0), (105, 1, 1, 1, 5),
              (105, 0, 6, 6, 5)])  # fmt: skip
    pair = r12.atm_pair(o, 101.0)
    assert pair is not None
    assert float(pair[0][0]) == 105.0  # 100's put did not trade
    assert r12.exit_value(o, 100, True, 101) == (3.0, "close")
    assert r12.exit_value(o, 100, False, 101) == (2.0, "settle")
    assert r12.exit_value(o, 90, False, 85) == (5.0, "future")
    assert r12.exit_value(None, 90, True, 95) == (5.0, "future")


def flat() -> tuple[r10.Ctx10, r12.Book12, r10.Period10]:
    c = ctx({"A": [100.0] * 7})
    p = r12.periods12(c)[0]
    entry = opts([(100, 1, 3, 3, 5), (100, 0, 3, 3, 5)])
    exit_ = opts([(100, 1, 2.5, 2.5, 5), (100, 0, 2.5, 2.5, 5)])
    return c, {p.month: {"entry": {"A": entry}, "exit": {"A": exit_}}}, p


def test_periods_exit_the_day_before_expiry() -> None:
    _, _, p = flat()
    assert (p.signal, p.entry, p.exit, p.expiry) == (1, 2, 4, 20200109)


def test_short_and_long_straddles_mirror_each_other_less_costs() -> None:
    c, book, p = flat()
    s = r12.straddle(c, book, "A", p, True, r12.Costs())
    lg = r12.straddle(c, book, "A", p, False, r12.Costs())
    assert s is not None
    assert lg is not None
    assert s.exit_sources == ("close", "close")
    f0 = float(r10.price(r10.contract(c.fut[p.entry]["A"], p.expiry)))
    gross = (6.0 - 5.0) / f0
    assert s.legs < gross
    assert s.legs + lg.legs < 0
    # a flat future gives the hedge nothing but costs
    assert s.hedge <= 0
    assert lg.hedge <= 0
    d = r12.straddle(c, book, "A", p, True, r12.Costs(2.0))
    assert d is not None
    assert gross - d.ret == pytest.approx(2 * (gross - s.ret))


def test_hedge_offsets_a_move_in_the_future() -> None:
    c = ctx({"A": [100.0, 100, 100, 104, 108, 108, 108]})
    p = r12.periods12(c)[0]
    book = {p.month: {"entry": {"A": opts([(100, 1, 3, 3, 5), (100, 0, 3, 3, 5)])}, "exit": {}}}
    t = r12.straddle(c, book, "A", p, True, r12.Costs(0.0))
    assert t is not None
    assert t.exit_sources == ("future", "future")
    assert t.legs < 0  # the short call lost
    assert t.hedge > 0  # long futures against it gained


def test_corporate_action_in_the_period_skips_the_stock() -> None:
    c = ctx({"A": [100.0, 100, 100, 50, 50, 50, 50]}, {"A": [0.0] * 7})
    p = r12.periods12(c)[0]
    assert r12.path(c, "A", p) is None
    c2 = ctx({"A": [100.0, 100, 100, 101, 102, 102, 102]}, {"A": [0.0, 0, 0, 0.01, 0.0099, 0, 0]})
    assert r12.path(c2, "A", p) == pytest.approx([100.1, 101.101, 102.102])  # the 9 Jan contract is 0.1% up


def test_realised_vol_needs_enough_history() -> None:
    c = ctx({"A": [100.0] * 7}, {"A": [0.01, -0.01] * 3 + [0.0]})
    p = r12.periods12(c)[0]
    assert math.isnan(r12.realised_vol(c, "A", p))


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 69) == r12.ALPHA12
    assert sum(len(i.grid) for i in r12.IDEAS12.values()) == 6
    st = {"mean_month": 0.01, "years_up": 4, "years": 6, "p_one_sided": 0.0007}
    assert r12.passes12(st)
    assert not r12.passes12({**st, "p_one_sided": 0.00073})
