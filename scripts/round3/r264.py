"""Round 264: trading the Nifty for the day on the morning put-call ratio (docs/round264_plan.md)."""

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

OUT264 = ROOT / "results" / "round264"
N_TESTS264 = 368
BAR264 = 0.05 / N_TESTS264
HI, LO = 1.3, 0.7
SLIP = 0.0002


def pcr_table() -> pd.DataFrame:
    """Per day: PCR at 9:20 from the nearest weekly expiry, strikes counted on each side, spot 9:20 and 15:15."""
    path = ROOT / "data" / "india" / "pcr264.pkl"
    if path.exists():
        cached: pd.DataFrame = pd.read_pickle(path)  # noqa: S301 (our own cache)
        return cached
    ix = pd.read_parquet(r262.HF / "index" / "NIFTY.parquet", columns=["timestamp", "close", "trading_day"])
    ix["d"], ix["t"] = r262.day_int(ix["trading_day"]), r262.hhmm(ix["timestamp"])
    sp = ix[ix["t"].isin([920, 1515])].pivot_table(index="d", columns="t", values="close", aggfunc="last").dropna()
    rows: dict[int, dict[str, Any]] = {}
    for f in sorted((r262.HF / "options" / "NIFTY").glob("*.parquet")):
        e = int(f.stem.replace("-", ""))
        o = pd.read_parquet(f, columns=["timestamp", "open_interest", "trading_day", "strike", "option_type"])
        o["d"] = r262.day_int(o["trading_day"])
        o = o[o["d"] <= e]
        o = o.assign(t=r262.hhmm(o["timestamp"]))
        o = o[(o["t"] >= 915) & (o["t"] <= 920)].sort_values("t")
        last = o.groupby(["d", "strike", "option_type"])["open_interest"].last().reset_index()
        for d, g in last.groupby("d"):
            d = int(d)
            if d in rows or d not in sp.index:  # files in expiry order: the first holding a day is its nearest expiry
                continue
            ce, pe = g[g["option_type"] == "CE"], g[g["option_type"] == "PE"]
            oi_c, oi_p = float(ce["open_interest"].sum()), float(pe["open_interest"].sum())
            rows[d] = {"d": d, "pcr": oi_p / oi_c if oi_c > 0 else np.nan, "n_ce": int((ce["open_interest"] > 0).sum()),
                       "n_pe": int((pe["open_interest"] > 0).sum()), "s920": float(sp.loc[d, 920]),
                       "s1515": float(sp.loc[d, 1515])}  # fmt: skip
    for d in sp.index:
        if int(d) not in rows:
            rows[int(d)] = {"d": int(d), "pcr": np.nan, "n_ce": 0, "n_pe": 0, "s920": float(sp.loc[d, 920]),
                            "s1515": float(sp.loc[d, 1515])}  # fmt: skip
    out = pd.DataFrame(sorted(rows.values(), key=lambda r: r["d"])).set_index("d")
    pd.to_pickle(out, path)
    return out


def daily(tab: pd.DataFrame, follow: bool, scale: float = 1.0, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    ok = (tab["n_ce"] >= 20) & (tab["n_pe"] >= 20) & np.isfinite(tab["pcr"])
    pos = np.where(tab["pcr"] > HI, 1.0, np.where(tab["pcr"] < LO, -1.0, 0.0)) * (1 if follow else -1)
    pos = np.where(ok, pos, 0.0)
    ret = tab["s1515"].to_numpy() / tab["s920"].to_numpy() - 1.0
    cost = 0.0 if gross else r255.round_trip(SLIP, scale)
    r = pos * ret - np.abs(pos) * cost
    return tab.index.to_numpy(dtype=np.int64), np.asarray(r, dtype=np.float64)


def main(stage: str) -> None:
    OUT264.mkdir(parents=True, exist_ok=True)
    tab = pcr_table()
    fit = tab[(tab.index >= r262.FIT262[0]) & (tab.index <= r262.FIT262[1])]
    if stage == "check":
        good = (fit["n_ce"] >= 20) & (fit["n_pe"] >= 20)
        res = {"days": len(fit), "share": float(good.mean()), "ok": bool(good.mean() >= 0.95),
               "share_long_signal": float((fit["pcr"] > HI).mean()),
               "share_short_signal": float((fit["pcr"] < LO).mean()),
               "median_pcr": float(fit["pcr"].median())}  # fmt: skip
        save(OUT264 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    if not json.loads((OUT264 / "data_check.json").read_text())["ok"]:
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
            save(OUT264 / "gross.json", [{"direction": g["direction"], "ann_return_before_costs": g["ann_return"],
                                          "t_nw": g["t_nw"]} for g in grid])  # fmt: skip
            return
        q = [g for g in grid if g["qualifies"]]
        frozen = max(q, key=lambda g: g["sharpe"])["direction"] if q else "none qualified"
        save(OUT264 / "fit.json", {"grid": grid})
        save(OUT264 / "frozen.json", {"direction": frozen})
        print("frozen", frozen)
        return
    frozen = json.loads((OUT264 / "frozen.json").read_text())["direction"]
    if frozen == "none qualified":
        print("nothing to test")
        return
    follow = frozen == "follow"
    d, r = daily(tab, follow)
    _, r15 = daily(tab, follow, scale=1.5)
    m, x = monthly(d, r, *r262.TEST262)
    _, x15 = monthly(d, r15, *r262.TEST262)
    out = {**judge(m, x, x15, BAR264), "direction": frozen,
           "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
    save(OUT264 / "test_pcr.json", out)
    print("test", frozen, round(out["ann_return"], 4), round(out["t_nw"], 2), out["p_one_sided"], out["passes"])


if __name__ == "__main__":
    main(sys.argv[1])
