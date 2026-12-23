"""Round 266: trading the Nifty for the rest of the day on early option volume flow (docs/round266_plan.md).

python r266.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import pandas as pd
import r255
import r262
from pit import judge
from r3common import ROOT, monthly, qualifies, save, summarise

OUT266 = ROOT / "results" / "round266"
N_TESTS266 = 370
BAR266 = 0.05 / N_TESTS266
BAND = 0.02
MIN_STRIKES = 10
LOOKBACK, MIN_HIST = 40, 30
Z = 1.0
SLIP = 0.0002
KEY = ["timestamp", "strike", "option_type"]


def day_flow(g: pd.DataFrame, spot: float) -> dict[str, Any]:
    """Flow and traded-strike counts from one day's option bars (already cut to 9:16-10:00 and cleaned)."""
    near = g[np.abs(g["strike"] / spot - 1.0) <= BAND]
    vol = near.groupby(["option_type", "strike"])["volume"].sum()
    c = vol.get("CE", pd.Series(dtype=float))
    p = vol.get("PE", pd.Series(dtype=float))
    vc, vp = float(c.sum()), float(p.sum())
    n_ce, n_pe = int((c > 0).sum()), int((p > 0).sum())
    ok = n_ce >= MIN_STRIKES and n_pe >= MIN_STRIKES and vc + vp > 0
    return {"vc": vc, "vp": vp, "n_ce": n_ce, "n_pe": n_pe, "flow": (vc - vp) / (vc + vp) if ok else np.nan}


def flow_table() -> pd.DataFrame:
    """Per trading day: flow, near strikes traded per side, spot at 9:20, 10:00 and 15:15."""
    path = ROOT / "data" / "india" / "flow266.pkl"
    if path.exists():
        cached: pd.DataFrame = pd.read_pickle(path)  # noqa: S301 (our own cache)
        return cached
    ix = pd.read_parquet(r262.HF / "index" / "NIFTY.parquet", columns=["timestamp", "close", "trading_day"])
    ix["d"], ix["t"] = r262.day_int(ix["trading_day"]), r262.hhmm(ix["timestamp"])
    sp = ix[ix["t"].isin([920, 1000, 1515])].pivot_table(index="d", columns="t", values="close", aggfunc="last")
    sp = sp.dropna()
    rows: dict[int, dict[str, Any]] = {}
    conflicts = 0
    for f in sorted((r262.HF / "options" / "NIFTY").glob("*.parquet")):
        e = int(f.stem.replace("-", ""))
        o = pd.read_parquet(f, columns=["timestamp", "volume", "trading_day", "strike", "option_type"])
        o["d"] = r262.day_int(o["trading_day"])
        o = o[o["d"] <= e]
        o = o.assign(t=r262.hhmm(o["timestamp"]))
        o = o[(o["t"] >= 916) & (o["t"] <= 1000)].drop_duplicates()
        conflicts += int(o.duplicated(KEY).sum())
        o = o.drop_duplicates(KEY)
        for d, g in o.groupby("d"):
            d = int(d)
            if d in rows or d not in sp.index:  # files in expiry order: the first holding a day is its nearest expiry
                continue
            rows[d] = {"d": d, **day_flow(g, float(sp.loc[d, 920]))}
    empty = {"vc": 0.0, "vp": 0.0, "n_ce": 0, "n_pe": 0, "flow": np.nan}
    out = pd.DataFrame([rows.get(int(d), {"d": int(d), **empty}) for d in sp.index]).set_index("d").sort_index()
    out["s920"], out["s1000"], out["s1515"] = sp[920], sp[1000], sp[1515]
    out["z"] = zscore(out["flow"])
    out.attrs["conflicts"] = conflicts
    pd.to_pickle(out, path)
    return out


def zscore(flow: pd.Series) -> pd.Series:
    """z of each day's flow against the previous LOOKBACK trading days (today excluded), MIN_HIST flows needed."""
    prev = flow.shift(1).rolling(LOOKBACK, min_periods=MIN_HIST)
    return (flow - prev.mean()) / prev.std(ddof=1)


def daily(tab: pd.DataFrame, follow: bool, scale: float = 1.0, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    z = tab["z"].to_numpy(dtype=np.float64)
    pos = np.where(z > Z, 1.0, np.where(z < -Z, -1.0, 0.0)) * (1 if follow else -1)
    pos = np.where(np.isfinite(z), pos, 0.0)
    ret = tab["s1515"].to_numpy() / tab["s1000"].to_numpy() - 1.0
    cost = 0.0 if gross else r255.round_trip(SLIP, scale)
    r = pos * ret - np.abs(pos) * cost
    return tab.index.to_numpy(dtype=np.int64), np.asarray(r, dtype=np.float64)


def main(stage: str) -> None:
    OUT266.mkdir(parents=True, exist_ok=True)
    tab = flow_table()
    fit = tab[(tab.index >= r262.FIT262[0]) & (tab.index <= r262.FIT262[1])]
    if stage == "check":
        good = (fit["n_ce"] >= MIN_STRIKES) & (fit["n_pe"] >= MIN_STRIKES)
        res = {"days": len(fit), "share": float(good.mean()), "ok": bool(good.mean() >= 0.95),
               "differing_duplicate_keys": int(tab.attrs.get("conflicts", -1)),
               "median_strikes_ce": float(fit["n_ce"].median()), "median_strikes_pe": float(fit["n_pe"].median()),
               "days_with_z": int(np.isfinite(fit["z"]).sum()), "share_z_above": float((fit["z"] > Z).mean()),
               "share_z_below": float((fit["z"] < -Z).mean()), "median_flow": float(fit["flow"].median())}  # fmt: skip
        save(OUT266 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    if not json.loads((OUT266 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        grid = []
        for follow in (True, False):
            d, r = daily(tab, follow, gross=stage == "gross")
            m, x = monthly(d, r, *r262.FIT262)
            st = summarise(m, x)
            grid.append({"direction": "follow" if follow else "fade", **st, "qualifies": qualifies(st)})
            print(stage, grid[-1]["direction"], round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"],
                  st["years"], qualifies(st))  # fmt: skip
        if stage == "gross":
            save(OUT266 / "gross.json", [{"direction": g["direction"], "ann_return_before_costs": g["ann_return"],
                                          "t_nw": g["t_nw"], "years_up": g["years_up"]} for g in grid])  # fmt: skip
            return
        q = [g for g in grid if g["qualifies"]]
        frozen = max(q, key=lambda g: g["sharpe"])["direction"] if q else "none qualified"
        save(OUT266 / "fit.json", {"grid": grid})
        save(OUT266 / "frozen.json", {"direction": frozen})
        print("frozen", frozen)
        return
    frozen = json.loads((OUT266 / "frozen.json").read_text())["direction"]
    if frozen == "none qualified":
        print("nothing to test")
        return
    follow = frozen == "follow"
    d, r = daily(tab, follow)
    _, r15 = daily(tab, follow, scale=1.5)
    m, x = monthly(d, r, *r262.TEST262)
    _, x15 = monthly(d, r15, *r262.TEST262)
    out = {**judge(m, x, x15, BAR266), "direction": frozen,
           "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
    save(OUT266 / "test_flow.json", out)
    print("test", frozen, round(out["ann_return"], 4), round(out["t_nw"], 2), out["p_one_sided"], out["passes"])


if __name__ == "__main__":
    main(sys.argv[1])
