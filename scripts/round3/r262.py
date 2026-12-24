"""Round 262: the 9:20 short straddle on Nifty and Bank Nifty options (docs/round262_plan.md).

Reads the Hugging Face dataset thetrademarkk/india-index-options-1m (CC BY-NC 4.0) from HF262 (default
data/india-index-options-1m): index/{NIFTY,BANKNIFTY}.parquet and options/{SYMBOL}/{EXPIRY}.parquet.

    python r262.py check | fit | gross | test
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pit import judge
from r3common import ROOT, monthly, qualifies, save, summarise
from r7 import GST, NSE_OPT, SEBI, SLIP_MIN, SLIP_PCT, STAMP_OPT, STT_OPT

HF = Path(os.environ.get("HF262", ROOT / "data" / "india-index-options-1m"))
OUT262 = ROOT / "results" / "round262"
FIT262 = (20210601, 20231231)
TEST262 = (20240101, 20260630)
N_TESTS262 = 365
BAR262 = 0.05 / N_TESTS262
STOPS = (0.25, 0.5, None)
IDEAS = {"nifty_all": ("NIFTY", 50, 75, False), "nifty_expiry": ("NIFTY", 50, 75, True),
         "bank_all": ("BANKNIFTY", 100, 35, False)}  # fmt: skip


def hhmm(ts: pd.Series) -> np.ndarray:
    t = pd.to_datetime(ts)
    return np.asarray(t.dt.hour * 100 + t.dt.minute)


def day_int(s: pd.Series) -> np.ndarray:
    return np.asarray(s.astype(str).str.replace("-", "").str[:8].astype(int))


def spot_at_920(sym: str) -> dict[int, float]:
    df = pd.read_parquet(HF / "index" / f"{sym}.parquet", columns=["timestamp", "close", "trading_day"])
    df["d"], df["t"] = day_int(df["trading_day"]), hhmm(df["timestamp"])
    x = df[df["t"] == 920]
    return dict(zip(x["d"].tolist(), x["close"].astype(float).tolist(), strict=True))


def leg_cost(p: float, lot: int, side: str, scale: float = 1.0) -> float:
    fees = (NSE_OPT * p + SEBI * p + 20.0 / lot) * (1 + GST)
    slip = max(SLIP_PCT * p, SLIP_MIN)
    tax = STT_OPT * p if side == "sell" else STAMP_OPT * p
    return scale * (tax + fees + slip)


def leg_trade(bars: pd.DataFrame, stop: float | None) -> tuple[float, float] | None:
    """(entry, exit) for one short leg from its minute bars of one day, or None if it can't be priced."""
    t = bars["t"].to_numpy()
    ent = bars[(t >= 916) & (t <= 920)]
    if ent.empty:
        return None
    entry = float(ent["close"].iloc[-1])
    after = bars[(t > 920) & (t <= 1515)]
    ex = after[after["t"] >= 1500]
    if ex.empty or entry <= 0:
        return None
    if stop is not None:
        level = entry * (1 + stop)
        hit = after[after["high"].to_numpy() >= level]
        if not hit.empty:
            return entry, max(level, float(hit["open"].iloc[0]))
    return entry, float(ex["close"].iloc[-1])


CACHE262 = ROOT / "data" / "india" / "legs262_{}.pkl"


def days_and_legs(idea: str) -> list[dict[str, Any]]:
    """Per trading day: date, spot, and the two at-the-money legs' bars (cached per symbol and day set)."""
    path = Path(str(CACHE262).format(idea))
    if path.exists():
        cached: list[dict[str, Any]] = pd.read_pickle(path)  # noqa: S301 (our own cache)
        return cached
    sym, step, _, expiry_only = IDEAS[idea]
    spot = spot_at_920(sym)
    atm = {d: round(v / step) * step for d, v in spot.items()}
    files = sorted((HF / "options" / sym).glob("*.parquet"))
    exps = [int(f.stem.replace("-", "")) for f in files]
    out: list[dict[str, Any]] = []
    done: set[int] = set()
    cols = ["timestamp", "open", "high", "close", "trading_day", "strike", "option_type"]
    for f, e in zip(files, exps, strict=True):
        o = pd.read_parquet(f, columns=cols)
        o["d"] = day_int(o["trading_day"])
        o = o[o["strike"].to_numpy() == o["d"].map(atm).to_numpy()]  # keep only each day's at-the-money strike
        o = o.assign(t=hhmm(o["timestamp"]))
        for d, g in o.groupby("d"):
            d = int(d)
            # files are in expiry order, so the first file holding a day is its nearest expiry on or after it
            if d in done or d > e or (expiry_only and d != e):
                continue
            done.add(d)
            legs = {
                ot: g[g["option_type"] == ot].sort_values("t")[["t", "open", "high", "close"]] for ot in ("CE", "PE")
            }
            out.append({"d": d, "spot": spot[d], "expiry": e, "legs": legs})
    if expiry_only:
        # every expiry day with a 9:20 spot should be priced; ones with no at-the-money bars count as unpriced
        for e in exps:
            if e in spot and e not in done:
                out.append({"d": e, "spot": spot[e], "expiry": e, "legs": None})
    else:
        for d in spot:
            if d not in done and any(x >= d for x in exps):
                out.append({"d": d, "spot": spot[d], "expiry": None, "legs": None})
    out.sort(key=lambda r: r["d"])
    pd.to_pickle(out, path)
    return out


def daily(rows: list[dict[str, Any]], lot: int, stop: float | None, scale: float = 1.0,
          gross: bool = False) -> tuple[np.ndarray, np.ndarray, int]:  # fmt: skip
    ds, rs, missing = [], [], 0
    for r in rows:
        if r["legs"] is None:
            missing += 1
            continue
        tr = [leg_trade(r["legs"][ot], stop) for ot in ("CE", "PE")]
        if any(x is None for x in tr):
            missing += 1
            continue
        pnl = 0.0
        for x in tr:
            assert x is not None
            entry, exit_ = x
            pnl += entry - exit_
            if not gross:
                pnl -= leg_cost(entry, lot, "sell", scale) + leg_cost(exit_, lot, "buy", scale)
        ds.append(r["d"])
        rs.append(pnl / r["spot"])
    return np.array(ds, dtype=np.int64), np.array(rs, dtype=np.float64), missing


def main(stage: str) -> None:
    OUT262.mkdir(parents=True, exist_ok=True)
    rows = {i: days_and_legs(i) for i in IDEAS}
    if stage == "check":
        res: dict[str, Any] = {}
        for i, rr in rows.items():
            fit = [r for r in rr if FIT262[0] <= r["d"] <= FIT262[1]]
            d, _, miss = daily(fit, IDEAS[i][2], None)
            share = len(d) / max(1, len(fit))
            res[i] = {"days": len(fit), "priced": len(d), "share": share, "ok": bool(share >= 0.95)}
        save(OUT262 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    chk = json.loads((OUT262 / "data_check.json").read_text())
    if stage in ("fit", "gross"):
        grid = []
        for i, rr in rows.items():
            if not chk[i]["ok"]:
                continue
            for s in STOPS:
                d, r, miss = daily(rr, IDEAS[i][2], s, gross=stage == "gross")
                m, x = monthly(d, r, *FIT262)
                st = summarise(m, x)
                grid.append({"idea": i, "stop": s, **st, "missing_days": miss, "qualifies": qualifies(st)})
                print(stage, i, s, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"],
                      qualifies(st), flush=True)  # fmt: skip
        if stage == "gross":
            save(OUT262 / "gross.json", [{"idea": g["idea"], "stop": g["stop"], "ann_return_before_costs":
                                          g["ann_return"], "t_nw": g["t_nw"]} for g in grid])  # fmt: skip
            return
        frozen = {}
        for i in IDEAS:
            q = [g for g in grid if g["idea"] == i and g["qualifies"]]
            frozen[i] = max(q, key=lambda g: g["sharpe"])["stop"] if q else "none qualified"
        save(OUT262 / "fit.json", {"grid": grid})
        save(OUT262 / "frozen.json", frozen)
        print("frozen", frozen)
        return
    frozen = json.loads((OUT262 / "frozen.json").read_text())
    for i, s in frozen.items():
        if s == "none qualified":
            continue
        lot = IDEAS[i][2]
        d, r, miss = daily(rows[i], lot, s)
        d15, r15, _ = daily(rows[i], lot, s, scale=1.5)
        m, x = monthly(d, r, *TEST262)
        _, x15 = monthly(d15, r15, *TEST262)
        out = {**judge(m, x, x15, BAR262), "idea": i, "stop": s, "missing_days": miss,
               "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT262 / f"test_{i}.json", out)
        print("test", i, s, round(out["ann_return"], 4), round(out["t_nw"], 2), out["p_one_sided"], out["checks"],
              out["passes"])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1])
