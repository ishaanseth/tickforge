"""Round 267: last-half-hour momentum on Nifty when option dealers are short gamma (docs/round267_plan.md).

Reads the Hugging Face 1-minute Nifty index and weekly option bars from r262.HF.

    python r267.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import r262
from pit import judge
from r3common import ROOT, monthly, qualifies, save, summarise
from scipy.special import ndtr

OUT267 = ROOT / "results" / "round267"
CACHE267 = ROOT / "data" / "india" / "gex267.pkl"
FIT267, TEST267 = r262.FIT262, r262.TEST262
N_TESTS267 = 373
BAR267 = 0.05 / N_TESTS267
RATE, BAND, STEP, LOT, MIN_COVER = 0.065, 0.05, 50, 75, 0.5
VERSIONS = ("gex", "always")
SIGNAL_T, ENTRY_T, EXIT_T = 1459, (1500, 1502), (1520, 1528)


def b76_vec(s: float, k: np.ndarray, sig: np.ndarray, t: float, call: np.ndarray) -> np.ndarray:
    """Black-76 on spot (forward s e^{rt}, discounted by e^{-rt}), vectorised over strikes and volatilities."""
    f, disc = s * np.exp(RATE * t), np.exp(-RATE * t)
    sq = sig * np.sqrt(t)
    d1 = (np.log(f / k) + 0.5 * sq * sq) / sq
    d2 = d1 - sq
    c = disc * (f * ndtr(d1) - k * ndtr(d2))
    p = disc * (k * ndtr(-d2) - f * ndtr(-d1))
    return np.asarray(np.where(call, c, p), dtype=np.float64)


def iv_vec(price: np.ndarray, s: float, k: np.ndarray, t: float, call: np.ndarray) -> np.ndarray:
    """Implied volatility by bisection on [0.0001, 5]; NaN where the price is outside the model's range."""
    n = len(price)
    lo, hi = np.full(n, 1e-4), np.full(n, 5.0)
    ok = (price > 0) & (b76_vec(s, k, lo, t, call) < price) & (price < b76_vec(s, k, hi, t, call))
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        above = b76_vec(s, k, mid, t, call) > price
        hi = np.where(above, mid, hi)
        lo = np.where(above, lo, mid)
    return np.where(ok, 0.5 * (lo + hi), np.nan)


def gamma(s: float, k: np.ndarray, sig: np.ndarray, t: float) -> np.ndarray:
    f = s * np.exp(RATE * t)
    sq = sig * np.sqrt(t)
    d1 = (np.log(f / k) + 0.5 * sq * sq) / sq
    return np.asarray(np.exp(-0.5 * d1 * d1) / np.sqrt(2 * np.pi) / (s * sq), dtype=np.float64)


def year_frac(d: int, e: int) -> float:
    a, b = date(d // 10000, d // 100 % 100, d % 100), date(e // 10000, e // 100 % 100, e % 100)
    return ((b - a).days + 30.0 / (24 * 60)) / 365.0


def gex(q: pd.DataFrame, s: float, t: float) -> tuple[float, float]:
    """(GEX, cover) from one day's last quotes (strike, option_type, close, open_interest) before the signal."""
    q = q[np.abs(q["strike"].to_numpy(dtype=float) - s) <= BAND * s + 1e-6]
    grid = np.arange(np.floor(s * (1 - BAND) / STEP) * STEP, s * (1 + BAND) + STEP, STEP)
    grid = grid[np.abs(grid - s) <= BAND * s + 1e-6]
    if q.empty or len(grid) == 0:
        return float("nan"), 0.0
    k = q["strike"].to_numpy(dtype=float)
    call = (q["option_type"] == "CE").to_numpy()
    sig = iv_vec(q["close"].to_numpy(dtype=float), s, k, t, call)
    x = pd.DataFrame({"k": k, "call": call, "sig": sig, "oi": q["open_interest"].to_numpy(dtype=float)})
    other = x.assign(call=~x["call"]).set_index(["k", "call"])["sig"]
    other = other[~other.index.duplicated()]
    fb = other.reindex(pd.MultiIndex.from_arrays([x["k"], x["call"]])).to_numpy()
    x["sig"] = np.where(np.isfinite(x["sig"]), x["sig"], fb)
    x = x[np.isfinite(x["sig"]) & (x["sig"] > 0)]
    if x.empty:
        return float("nan"), 0.0
    g = gamma(s, x["k"].to_numpy(), x["sig"].to_numpy(), t) * x["oi"].to_numpy() * s * s
    total = float(np.sum(np.where(x["call"], g, -g)))
    both = x.groupby("k")["call"].nunique()
    cover = float(np.isin(grid, both[both == 2].index.to_numpy()).mean())
    return total, cover


def spot_bars() -> pd.DataFrame:
    ix = pd.read_parquet(r262.HF / "index" / "NIFTY.parquet", columns=["timestamp", "close", "trading_day"])
    ix["d"], ix["t"] = r262.day_int(ix["trading_day"]), r262.hhmm(ix["timestamp"])
    ix = ix.sort_values("timestamp")
    out = pd.DataFrame({f"s{h:04d}": ix[ix["t"] == h].groupby("d")["close"].last() for h in (920, SIGNAL_T, 1500)})
    return out.dropna(subset=["s0920", f"s{SIGNAL_T}"])


def leg_prices(bars: pd.DataFrame) -> tuple[float, float]:
    """(entry, exit) closes of one leg: first bar in ENTRY_T, last bar in EXIT_T; NaN where missing."""
    t = bars["t"].to_numpy()
    ent = bars[(t >= ENTRY_T[0]) & (t <= ENTRY_T[1])]
    ex = bars[(t >= EXIT_T[0]) & (t <= EXIT_T[1])]
    return (float(ent["close"].iloc[0]) if len(ent) else np.nan, float(ex["close"].iloc[-1]) if len(ex) else np.nan)


def table() -> pd.DataFrame:
    """Per trading day: spots, move, expiry, GEX, cover and the at-the-money legs' entry and exit prices (cached)."""
    if CACHE267.exists():
        cached: pd.DataFrame = pd.read_pickle(CACHE267)  # noqa: S301 (our own cache)
        return cached
    sp = spot_bars()
    sig_s = sp[f"s{SIGNAL_T}"]
    atm = (sig_s / STEP).round() * STEP
    files = sorted((r262.HF / "options" / "NIFTY").glob("*.parquet"))
    rows: dict[int, dict[str, Any]] = {}
    cols = ["timestamp", "close", "open_interest", "trading_day", "strike", "option_type"]
    for f in files:
        e = int(f.stem.replace("-", ""))
        o = pd.read_parquet(f, columns=cols)
        o["d"] = r262.day_int(o["trading_day"])
        # files are in expiry order, so the first file holding a day is its nearest expiry on or after it
        o = o[(o["d"] <= e) & ~o["d"].isin(list(rows)) & o["d"].isin(sp.index)]
        if o.empty:
            continue
        o = o.assign(t=r262.hhmm(o["timestamp"])).sort_values("timestamp")
        last = o[o["t"] <= SIGNAL_T].groupby(["d", "strike", "option_type"]).last().reset_index()
        quotes = {int(d): g for d, g in last.groupby("d")}
        legs = o[o["strike"].to_numpy() == o["d"].map(atm).to_numpy()]
        legs = {(int(d), ot): g for (d, ot), g in legs.groupby(["d", "option_type"])}
        for d in sorted(set(o["d"].tolist())):
            d = int(d)
            s = float(sig_s.loc[d])
            gx, cover = gex(quotes[d], s, year_frac(d, e)) if d in quotes else (float("nan"), 0.0)
            row: dict[str, Any] = {"d": d, "expiry": e, "atm": float(atm.loc[d]), "gex": gx, "cover": cover}
            for ot in ("CE", "PE"):
                g = legs.get((d, ot))
                row[f"{ot}_in"], row[f"{ot}_out"] = leg_prices(g) if g is not None else (np.nan, np.nan)
            rows[d] = row
        print("built", e, len(rows), flush=True)
    tab = sp.join(pd.DataFrame(list(rows.values())).set_index("d"), how="left")
    tab["move"] = tab[f"s{SIGNAL_T}"] / tab["s0920"] - 1.0
    tab["s_ret"] = tab["s1500"].fillna(tab[f"s{SIGNAL_T}"])
    tab["is_expiry"] = tab.index.to_numpy() == tab["expiry"].to_numpy()
    tab.index.name = "d"
    pd.to_pickle(tab, CACHE267)
    return tab


def usable(tab: pd.DataFrame) -> pd.Series:
    legs = tab[["CE_in", "CE_out", "PE_in", "PE_out"]].notna().all(axis=1)
    return legs & (tab["cover"] >= MIN_COVER) & np.isfinite(tab["gex"])


def positions(tab: pd.DataFrame, version: str) -> np.ndarray:
    side: np.ndarray = np.sign(tab["move"].to_numpy(dtype=float))
    if version == "always":
        return side
    neg = (tab["gex"].to_numpy(dtype=float) < 0) & (tab["cover"].to_numpy(dtype=float) >= MIN_COVER)
    return np.where(neg, side, 0.0)


def daily(
    tab: pd.DataFrame, version: str, scale: float = 1.0, gross: bool = False
) -> tuple[np.ndarray, np.ndarray, int]:
    """Day returns of the synthetic future, (dates, returns, days with a position but unpriced legs)."""
    pos = positions(tab, version)
    ci, co, pi, po = (tab[c].to_numpy(dtype=float) for c in ("CE_in", "CE_out", "PE_in", "PE_out"))
    ds, rs, missing = [], [], 0
    for j, d in enumerate(tab.index.to_numpy(dtype=np.int64)):
        p = pos[j]
        if p == 0 or not np.isfinite(p):
            ds.append(d)
            rs.append(0.0)
            continue
        if not np.all(np.isfinite([ci[j], co[j], pi[j], po[j]])):
            missing += 1
            continue
        pnl = p * ((co[j] - ci[j]) - (po[j] - pi[j]))
        if not gross:
            buy, sell = ("buy", "sell") if p > 0 else ("sell", "buy")  # long: buy the call, sell the put
            pnl -= r262.leg_cost(ci[j], LOT, buy, scale) + r262.leg_cost(co[j], LOT, sell, scale)
            pnl -= r262.leg_cost(pi[j], LOT, sell, scale) + r262.leg_cost(po[j], LOT, buy, scale)
        ds.append(d)
        rs.append(pnl / tab["s_ret"].iloc[j])
    return np.array(ds, dtype=np.int64), np.array(rs, dtype=np.float64), missing


def window(tab: pd.DataFrame, w: tuple[int, int]) -> pd.DataFrame:
    return tab[(tab.index >= w[0]) & (tab.index <= w[1])]


def neg_share(tab: pd.DataFrame) -> dict[str, float]:
    ok = (tab["cover"] >= MIN_COVER) & np.isfinite(tab["gex"])
    sh = float((tab.loc[ok, "gex"] < 0).mean())
    return {
        "share_gex_negative": sh,
        "flag_outside_10_90": bool(sh < 0.1 or sh > 0.9),
        "days_computable": int(ok.sum()),
    }


def main(stage: str) -> None:
    OUT267.mkdir(parents=True, exist_ok=True)
    tab = table()
    fit = window(tab, FIT267)
    if stage == "check":
        u = usable(fit)
        legs = fit[["CE_in", "CE_out", "PE_in", "PE_out"]].notna().all(axis=1)
        comp = float((fit["cover"] >= MIN_COVER).mean())
        res = {"days": len(fit), "usable": int(u.sum()), "share": float(u.mean()), "ok": bool(u.mean() >= 0.95),
               "legs_priced_share": float(legs.mean()), "gex_computable_share": comp,
               "median_cover": float(fit["cover"].median()), **neg_share(fit),
               "share_gex_negative_expiry_days": float((fit.loc[fit["is_expiry"], "gex"] < 0).mean())}  # fmt: skip
        save(OUT267 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    if not json.loads((OUT267 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        grid = []
        for v in VERSIONS:
            d, r, miss = daily(tab, v, gross=stage == "gross")
            m, x = monthly(d, r, *FIT267)
            st = summarise(m, x)
            sel = (d >= FIT267[0]) & (d <= FIT267[1])
            exp = tab["is_expiry"].reindex(d).to_numpy(dtype=bool)
            split = {k: {"mean_day_bp": float(r[sel & mk].mean() * 1e4), "days": int((sel & mk).sum()),
                         "traded_days": int((sel & mk & (r != 0)).sum())}
                     for k, mk in (("expiry_days", exp), ("other_days", ~exp))}  # fmt: skip
            grid.append({"version": v, **st, "missing_days": miss, "qualifies": qualifies(st), "split": split})
            print(stage, v, round(st["ann_return"], 4), round(st["t_nw"], 2), st["years_up"], st["years"],
                  qualifies(st), split, flush=True)  # fmt: skip
        if stage == "gross":
            save(OUT267 / "gross.json", [{"version": g["version"], "ann_return_before_costs": g["ann_return"],
                                          "t_nw": g["t_nw"], "years_up": g["years_up"], "split": g["split"]}
                                         for g in grid])  # fmt: skip
            return
        q = [g for g in grid if g["qualifies"]]
        frozen = max(q, key=lambda g: g["sharpe"])["version"] if q else "none qualified"
        save(OUT267 / "fit.json", {"grid": grid, **neg_share(fit)})
        save(OUT267 / "frozen.json", {"version": frozen})
        print("frozen", frozen)
        return
    frozen = json.loads((OUT267 / "frozen.json").read_text())["version"]
    if frozen == "none qualified":
        print("nothing to test")
        return
    d, r, miss = daily(tab, frozen)
    _, r15, _ = daily(tab, frozen, scale=1.5)
    m, x = monthly(d, r, *TEST267)
    _, x15 = monthly(d, r15, *TEST267)
    out = {**judge(m, x, x15, BAR267), "version": frozen, "missing_days": miss, **neg_share(window(tab, TEST267)),
           "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
    save(OUT267 / "test_gex_momentum.json", out)
    print("test", frozen, round(out["ann_return"], 4), round(out["t_nw"], 2), out["p_one_sided"], out["passes"])


if __name__ == "__main__":
    main(sys.argv[1])
