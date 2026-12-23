"""Round 250: checks on the frozen book after its test (descriptions only; nothing here is a new test).

- futures: the same daily picks, but each share that has a near-month stock future earns that future's open to close
  instead of the share's, from NSE's F&O files (an independent source for the open and the close);
- tick: the share book with half of NSE's ₹0.05 tick added as a cost on each side, on top of the plan's costs;
- circuits: how often a short ended the day closed at its high after a rise of 5% or more (a sign it may have been
  stuck at an upper price band, where an intraday short cannot be bought back);
- no ETFs: the book with exchange-traded funds left out of the universe.

Usage: python r250checks.py futures | all
"""

from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import ohlc250
import pandas as pd
import r250
from r3common import ROOT, save, summarise

FO = ROOT / "data" / "nsefo"
FUT_CACHE = ROOT / "data" / "india" / "fut250.pkl"
TICK = 0.05


def parse_fo(path: Path) -> dict[str, tuple[float, float]]:
    """symbol -> (open, close) of the nearest-expiry stock future traded that day."""
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode("utf-8", "replace")
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows)]
    ix = {h: i for i, h in enumerate(head)}
    new = "TckrSymb" in ix
    best: dict[str, tuple[str, float, float]] = {}
    for r in rows:
        if len(r) < len(head) - 1:
            continue
        if new:
            if r[ix["FinInstrmTp"]] != "STF":
                continue
            sym, exp, o, c = r[ix["TckrSymb"]], r[ix["XpryDt"]], r[ix["OpnPric"]], r[ix["ClsPric"]]
            vol = r[ix["TtlTradgVol"]]
        else:
            if r[ix["INSTRUMENT"]] != "FUTSTK":
                continue
            sym, exp, o, c = r[ix["SYMBOL"]], r[ix["EXPIRY_DT"]], r[ix["OPEN"]], r[ix["CLOSE"]]
            vol = r[ix["CONTRACTS"]]
            exp = pd.Timestamp(exp).strftime("%Y-%m-%d")
        try:
            o_, c_, v_ = float(o), float(c), float(vol)
        except ValueError:
            continue
        if v_ <= 0 or o_ <= 0 or c_ <= 0:
            continue
        if sym not in best or exp < best[sym][0]:
            best[sym] = (exp, o_, c_)
    return {s: (v[1], v[2]) for s, v in best.items()}


def futures_table() -> dict[int, dict[str, float]]:
    if FUT_CACHE.exists():
        cached: dict[int, dict[str, float]] = pd.read_pickle(FUT_CACHE)  # noqa: S301 (our own cache)
        return cached
    out = {}
    for f in sorted(FO.glob("*.zip")):
        d = int(f.stem)
        if d < 20210101:
            continue
        out[d] = {s: c / o - 1.0 for s, (o, c) in parse_fo(f).items()}
    pd.to_pickle(out, FUT_CACHE)
    return out


def picks(tab: dict[str, np.ndarray], pred: np.ndarray, n: int) -> pd.DataFrame:
    ok = np.isfinite(pred)
    df = pd.DataFrame({"td": tab["target_day"][ok], "p": pred[ok], "y": tab["y"][ok], "sym": tab["sym"][ok]})
    df["rk"] = df.groupby("td")["p"].rank(ascending=False, method="first")
    df["cnt"] = df.groupby("td")["p"].transform("size")
    df["side"] = np.where(df["rk"] <= n, 1, np.where(df["rk"] > df["cnt"] - n, -1, 0))
    return df[df["side"] != 0]


def book_from(df: pd.DataFrame, ret: str, n: int, cost: pd.Series | float) -> tuple[np.ndarray, np.ndarray]:
    x = df.assign(pnl=np.where(np.isfinite(df[ret]), df["side"] * df[ret] - cost, 0.0))
    s = x.groupby("td")["pnl"].sum() / n
    return s.index.to_numpy(), s.to_numpy()


def main(stage: str) -> None:
    tab = r250.load_table()
    pred = np.load(ROOT / "data" / "india" / "pred250_test.npy")
    n = json.loads((r250.OUT250 / "frozen.json").read_text())["n"]
    z = ohlc250.load()
    syms = z["symbols"]
    df = picks(tab, pred, n)
    df = df[(df["td"] >= 20210101) & (df["td"] < 20261201)].copy()
    df["symbol"] = syms[df["sym"].to_numpy()]
    rt = r250.round_trip()
    res: dict[str, Any] = {}
    # futures
    fut = futures_table()
    df["fut"] = [fut.get(int(d), {}).get(s, np.nan) for d, s in zip(df["td"], df["symbol"], strict=True)]
    has = df["fut"].notna()
    res["futures_share_of_picks"] = float(has.mean())
    sub = df[has]
    for name, col in (("share", "y"), ("future", "fut")):
        d, r = book_from(sub, col, n, rt)
        res[f"picks_with_futures_{name}"] = summarise(*r250.monthly(d, r, *r250.TEST250))
    # tick
    di = {int(d): i for i, d in enumerate(z["dates"])}
    prevc = np.array([z["close"][di[int(d)] - 1, j] for d, j in zip(df["td"], df["sym"], strict=True)])
    tick_cost = TICK / prevc  # half a tick on each side
    d, r = book_from(df, "y", n, rt + tick_cost)
    res["half_tick_each_side"] = summarise(*r250.monthly(d, r, *r250.TEST250))
    res["median_price_shorts"] = float(np.nanmedian(prevc[df["side"].to_numpy() < 0]))
    # circuits
    ti = np.array([di[int(d)] for d in df["td"]])
    hi, cl, pv = (z[k][ti, df["sym"].to_numpy()] for k in ("high", "close", "prev"))
    stuck = (df["side"].to_numpy() < 0) & (cl >= hi) & (cl / pv - 1.0 >= 0.05)
    res["short_days_closed_at_high_up_5pct"] = int(stuck.sum())
    res["short_positions"] = int((df["side"] < 0).sum())
    # no ETFs
    etf = df["symbol"].str.contains("BEES|ETF|IETF|GOLD|LIQUID|NIFTY|SENSEX|NEXT50|BANK1", regex=True)
    res["etf_share_of_picks"] = float(etf.mean())
    save(r250.OUT250 / "checks.json", res)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: v[kk] for kk in ("ann_return", "t_nw", "sharpe")})
                      for k, v in res.items()}, indent=1))  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
