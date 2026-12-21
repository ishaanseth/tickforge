"""Round 224: the skew premium in Bank Nifty options."""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r7  # noqa: E402
import r224  # noqa: E402

HEAD = (
    "INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,"
    "CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP,"
)


def test_the_bar() -> None:
    assert r224.N_TESTS224 == 314
    assert abs(r224.ALPHA224 - 0.05 / 314) < 1e-12


def test_parse_bank_keeps_only_bank_nifty() -> None:
    text = "\n".join([HEAD,
                      "OPTIDX,BANKNIFTY,30-Jan-2020,30000,PE,1,1,1,250,250,10,1,1,0,02-JAN-2020,",
                      "OPTIDX,NIFTY,30-Jan-2020,12000,PE,1,1,1,90,90,10,1,1,0,02-JAN-2020,"])  # fmt: skip
    got = r224.parse_bank(text)
    assert got == [r7.Opt(20200130, 30000.0, "PE", 250.0)]


def test_risk_reversal_settles_on_the_bank_close(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    put, call = r7.Opt(20200130, 28500.0, "PE", 200.0), r7.Opt(20200130, 31500.0, "CE", 150.0)
    c = r224.Ctx224([], {20200103: [put, call]}, {20200103: 30000.0, 20200130: 32000.0}, scale=0.0)
    got = r224.risk_reversal(c, 20200103, 202001, 0.05)
    assert got is not None
    # the put expires worthless (+200); the call pays 500 less its 150 premium (+350)
    assert math.isclose(got[0], 550.0 / 30000.0)
    assert got[2] == 20200130
