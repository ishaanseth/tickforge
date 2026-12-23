"""Round 263: hero-zero option buying on Nifty expiry afternoons (docs/round263_plan.md)."""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import numpy as np
import pandas as pd
import r262
from pit import judge
from r3common import ROOT, monthly, qualifies, save, summarise

OUT263 = ROOT / "results" / "round263"
N_TESTS263 = 367
BAR263 = 0.05 / N_TESTS263
TARGETS = (3.0, None)
IDEAS = ("strangle", "trend")
LOT = 75


def spots() -> pd.DataFrame:
    df = pd.read_parquet(r262.HF / "index" / "NIFTY.parquet", columns=["timestamp", "close", "trading_day"])
    df["d"], df["t"] = r262.day_int(df["trading_day"]), r262.hhmm(df["timestamp"])
    x = df[df["t"].isin([920, 1400])].pivot_table(index="d", columns="t", values="close", aggfunc="last")
    return x.dropna()


def legs_for(idea: str, s920: float, s1400: float) -> list[tuple[int, str]]:
    if idea == "strangle":
        return [(int(math.ceil(s1400 * 1.005 / 50) * 50), "CE"), (int(math.floor(s1400 * 0.995 / 50) * 50), "PE")]
    if s1400 > s920:
        return [(int(math.floor(s1400 / 50) * 50 + 50), "CE")]
    return [(int(math.ceil(s1400 / 50) * 50 - 50), "PE")]


def leg_trade(bars: pd.DataFrame, target: float | None) -> tuple[float, float] | None:
    t = bars["t"].to_numpy()
    ent = bars[(t >= 1356) & (t <= 1400)]
    if ent.empty:
        return None
    entry = float(ent["close"].iloc[-1])
    after = bars[(t > 1400) & (t <= 1515)]
    ex = after[after["t"] >= 1500]
    if ex.empty or entry <= 0:
        return None
    if target is not None:
        level = entry * target
        hit = after[after["high"].to_numpy() >= level]
        if not hit.empty:
            return entry, max(level, float(hit["open"].iloc[0]))
    return entry, float(ex["close"].iloc[-1])


def expiry_days() -> list[dict[str, Any]]:
    path = ROOT / "data" / "india" / "legs263.pkl"
    if path.exists():
        cached: list[dict[str, Any]] = pd.read_pickle(path)  # noqa: S301 (our own cache)
        return cached
    sp = spots()
    out: list[dict[str, Any]] = []
    for f in sorted((r262.HF / "options" / "NIFTY").glob("*.parquet")):
        e = int(f.stem.replace("-", ""))
        if e not in sp.index:
            continue
        s920, s1400 = float(sp.loc[e, 920]), float(sp.loc[e, 1400])
        o = pd.read_parquet(f, columns=["timestamp", "open", "high", "close", "trading_day", "strike", "option_type"])
        o = o[r262.day_int(o["trading_day"]) == e]
        o = o.assign(t=r262.hhmm(o["timestamp"]))
        bars = {}
        for idea in IDEAS:
            for k, ot in legs_for(idea, s920, s1400):
                bars[(k, ot)] = o[(o["strike"] == k) & (o["option_type"] == ot)].sort_values("t")[
                    ["t", "open", "high", "close"]
                ]
        out.append({"d": e, "s920": s920, "s1400": s1400, "bars": bars})
    pd.to_pickle(out, path)
    return out


def daily(rows: list[dict[str, Any]], idea: str, target: float | None, scale: float = 1.0,
          gross: bool = False) -> tuple[np.ndarray, np.ndarray, int]:  # fmt: skip
    ds, rs, missing = [], [], 0
    for r in rows:
        tr = [leg_trade(r["bars"][key], target) for key in legs_for(idea, r["s920"], r["s1400"])]
        if any(x is None for x in tr):
            missing += 1
            continue
        pnl = 0.0
        for x in tr:
            assert x is not None
            entry, exit_ = x
            pnl += exit_ - entry
            if not gross:
                pnl -= r262.leg_cost(entry, LOT, "buy", scale) + r262.leg_cost(exit_, LOT, "sell", scale)
        ds.append(r["d"])
        rs.append(pnl / r["s1400"])
    return np.array(ds, dtype=np.int64), np.array(rs, dtype=np.float64), missing


def main(stage: str) -> None:
    OUT263.mkdir(parents=True, exist_ok=True)
    rows = expiry_days()
    fit_rows = [r for r in rows if r262.FIT262[0] <= r["d"] <= r262.FIT262[1]]
    if stage == "check":
        res: dict[str, Any] = {}
        for idea in IDEAS:
            d, _, miss = daily(fit_rows, idea, None)
            share = len(d) / max(1, len(fit_rows))
            res[idea] = {"days": len(fit_rows), "priced": len(d), "share": share, "ok": bool(share >= 0.9)}
        save(OUT263 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    chk = json.loads((OUT263 / "data_check.json").read_text())
    if stage in ("fit", "gross"):
        grid = []
        for idea in IDEAS:
            if not chk[idea]["ok"]:
                continue
            for tg in TARGETS:
                d, r, miss = daily(rows, idea, tg, gross=stage == "gross")
                m, x = monthly(d, r, *r262.FIT262)
                st = summarise(m, x)
                grid.append({"idea": idea, "target": tg, **st, "missing_days": miss, "qualifies": qualifies(st)})
                print(stage, idea, tg, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"],
                      qualifies(st), flush=True)  # fmt: skip
        if stage == "gross":
            save(OUT263 / "gross.json", [{"idea": g["idea"], "target": g["target"], "ann_return_before_costs":
                                          g["ann_return"], "t_nw": g["t_nw"]} for g in grid])  # fmt: skip
            return
        frozen = {}
        for idea in IDEAS:
            q = [g for g in grid if g["idea"] == idea and g["qualifies"]]
            frozen[idea] = max(q, key=lambda g: g["sharpe"])["target"] if q else "none qualified"
        save(OUT263 / "fit.json", {"grid": grid})
        save(OUT263 / "frozen.json", frozen)
        print("frozen", frozen)
        return
    frozen = json.loads((OUT263 / "frozen.json").read_text())
    for idea, tg in frozen.items():
        if tg == "none qualified":
            continue
        d, r, miss = daily(rows, idea, tg)
        d15, r15, _ = daily(rows, idea, tg, scale=1.5)
        m, x = monthly(d, r, *r262.TEST262)
        _, x15 = monthly(d15, r15, *r262.TEST262)
        out = {**judge(m, x, x15, BAR263), "idea": idea, "target": tg, "missing_days": miss,
               "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT263 / f"test_{idea}.json", out)
        print("test", idea, tg, round(out["ann_return"], 4), round(out["t_nw"], 2), out["p_one_sided"], out["passes"])


if __name__ == "__main__":
    main(sys.argv[1])
