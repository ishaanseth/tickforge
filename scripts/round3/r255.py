"""Round 255: four retail breakout setups on the Nifty and Bank Nifty, traded within the session
(docs/round255_plan.md), ideas 345 to 348.

Usage: python r255.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import r250
from pit import judge
from r3common import ROOT, save, summarise
from r5common import BROKERAGE, GST, NSE_TXN, SEBI

OUT255 = ROOT / "results" / "round255"
DATA = ROOT / "data" / "india"
N_TESTS255 = 348  # 344 tests to round 254, 4 ideas here
ALPHA255 = 0.05 / N_TESTS255
FIT255 = (200801, 202012)
TEST255 = (202101, 202611)
INDEXES = {"nifty": 0.0002, "bank": 0.0003}  # slippage each way
IDEAS = ("prev_range", "cpr", "narrow_cpr", "nr7")
STT, STAMP = 0.0002, 0.00002


def round_trip(slip: float, scale: float = 1.0) -> float:
    fees = (NSE_TXN + SEBI + BROKERAGE) * (1 + GST)
    return scale * (STT + STAMP + 2 * fees + 2 * slip)


def load(name: str, path: Path = DATA) -> pd.DataFrame:
    """Daily open, high, low, close (exchange time zone) from a Yahoo chart file; days without a close dropped."""
    res = json.loads((path / f"{name}.json").read_text())["chart"]["result"][0]
    off = int(res["meta"].get("gmtoffset", 0))
    q = res["indicators"]["quote"][0]
    days = [int(datetime.fromtimestamp(int(t) + off, tz=timezone.utc).strftime("%Y%m%d")) for t in res["timestamp"]]
    df = pd.DataFrame({"day": days, "o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"]}, dtype=float)
    df["day"] = df["day"].astype(int)
    return df.dropna(subset=["c"]).drop_duplicates("day", keep="last").reset_index(drop=True)


def levels(df: pd.DataFrame, idea: str) -> pd.DataFrame:
    """Each day's buy and sell levels from earlier days only (NaN when the setup does not trade that day)."""
    h, low, c = df["h"].shift(1), df["l"].shift(1), df["c"].shift(1)
    if idea == "cpr":
        p = (h + low + c) / 3.0
        bc = (h + low) / 2.0
        tc = 2.0 * p - bc
        return pd.DataFrame({"buy": np.maximum(tc, bc), "sell": np.minimum(tc, bc)})
    buy, sell = h.copy(), low.copy()
    if idea == "narrow_cpr":
        p = (h + low + c) / 3.0
        width = (2.0 * p - 2.0 * (h + low) / 2.0).abs() / p
        cut = width.rolling(60, min_periods=60).quantile(0.2)
        on = width < cut
    elif idea == "nr7":
        rng = df["h"] - df["l"]
        on = (rng == rng.rolling(7, min_periods=7).min()).shift(1, fill_value=False)
    else:
        on = pd.Series(True, index=df.index)
    on = on.fillna(False).astype(bool)
    return pd.DataFrame({"buy": buy.where(on), "sell": sell.where(on)})


def trades(df: pd.DataFrame, idea: str, slip: float, scale: float = 1.0, gross: bool = False) -> np.ndarray:
    """Daily return of the setup: stop fills only after a near-side open, closed at the close."""
    lv = levels(df, idea)
    cost = 0.0 if gross else round_trip(slip, scale)
    o, h, low, c = (df[k].to_numpy() for k in ("o", "h", "l", "c"))
    b, s = lv["buy"].to_numpy(), lv["sell"].to_numpy()
    with np.errstate(invalid="ignore"):
        long_hit = np.isfinite(b) & (o < b) & (h >= b)
        short_hit = np.isfinite(s) & (o > s) & (low <= s)
        r = np.where(long_hit, c / b - 1.0 - cost, 0.0) + np.where(short_hit, s / c - 1.0 - cost, 0.0)
    return np.where(np.isfinite(r), r, 0.0)


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def clean(df: pd.DataFrame) -> pd.Series:
    """Days whose bar is usable: a high above the low and an open between them."""
    return (df["h"] > df["l"]) & (df["o"] >= df["l"]) & (df["o"] <= df["h"])


def main(stage: str) -> None:
    OUT255.mkdir(parents=True, exist_ok=True)
    dfs = {k: load(k) for k in INDEXES}
    if stage == "check":
        res: dict[str, Any] = {}
        for k, df in dfs.items():
            fit = (df["day"] // 100 >= FIT255[0]) & (df["day"] // 100 <= FIT255[1])
            share = float(clean(df)[fit].mean())
            res[k] = {"fit_days": int(fit.sum()), "share_clean": share, "ok": share >= 0.95}
        save(OUT255 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    chk = json.loads((OUT255 / "data_check.json").read_text())
    idx = [k for k in INDEXES if chk[k]["ok"]]
    if stage in ("fit", "gross"):
        rows = []
        for idea in IDEAS:
            for k in idx:
                df = dfs[k]
                r = trades(df, idea, INDEXES[k], gross=stage == "gross")
                s = summarise(*r250.monthly(df["day"].to_numpy(), r, *FIT255))
                rows.append({"idea": idea, "index": k, **s, "qualifies": qualifies(s)})
                print(stage, idea, k, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"])
        if stage == "gross":
            save(OUT255 / "gross.json", [{"idea": q["idea"], "index": q["index"],
                                          "ann_return_before_costs": q["ann_return"], "t_nw": q["t_nw"]}
                                         for q in rows])  # fmt: skip
            return
        frozen = {}
        for idea in IDEAS:
            q = [x for x in rows if x["idea"] == idea and x["qualifies"]]
            frozen[idea] = max(q, key=lambda x: x["sharpe"])["index"] if q else None
        save(OUT255 / "fit.json", {"grid": rows})
        save(OUT255 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        frozen = json.loads((OUT255 / "frozen.json").read_text())
        out = {}
        for idea, k in frozen.items():
            if k is None:
                continue
            df = dfs[k]
            m, x = r250.monthly(df["day"].to_numpy(), trades(df, idea, INDEXES[k]), *TEST255)
            _, x15 = r250.monthly(df["day"].to_numpy(), trades(df, idea, INDEXES[k], 1.5), *TEST255)
            v = judge(m, x, x15, ALPHA255)
            out[idea] = {"index": k, **v}
            print(idea, k, {z: v[z] for z in ("ann_return", "sharpe", "p_one_sided", "passes")})
        if not out:
            raise SystemExit("nothing frozen")
        save(OUT255 / "test.json", out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
