"""Crypto round C21: funding spread between the coin-margined (CM, inverse) and the USDT-margined perpetual of the
same coin on Binance (docs/crypto/C21_plan.md).

python c21.py fetch    # CM daily candles, funding files and 1m premium-index candles into data/crypto/binance_cm_perp/
python c21.py build    # cm_daily.npz, cm_funding_real.npz, cm_funding_rebuilt.npz
python c21.py check    # data check
python c21.py notes    # descriptive notes on a failed rebuild check (no effect on the verdict)
python c21.py fit      # fit the three hurdles, freeze the best qualifying one
python c21.py test     # one test of the frozen setting
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import c1
import c12
import numpy as np
import pandas as pd
from binance import _get

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C21"
CM = c1.ROOT / "data" / "crypto" / "binance_cm_perp"
URL = "https://data.binance.vision/data/futures/cm/monthly/"
COINS = [
    "BTC",
    "ETH",
    "BNB",
    "XRP",
    "ADA",
    "LINK",
    "LTC",
    "DOT",
    "BCH",
    "EOS",
    "TRX",
    "ETC",
    "FIL",
    "DOGE",
    "UNI",
    "XLM",
    "THETA",
    "EGLD",
    "SOL",
    "AVAX",
    "MATIC",
    "ATOM",
    "AXS",
    "SAND",
    "MANA",
    "NEAR",
    "FTM",
    "ALGO",
    "APE",
    "GMT",
    "OP",
    "XTZ",
    "GALA",
    "ROSE",
    "ENS",
    "CHZ",
    "APT",
    "AAVE",
    "VET",
    "ZIL",
    "RUNE",
    "CRV",
    "XMR",
    "LUNA",
    "ICP",
    "KSM",
    "WAVES",
]
KINDS = {  # local folder: (remote path, file name, first month, last month)
    "klines_1d": ("klines/{s}/1d/", "{s}-1d-{ym}.zip", "2020-08", "2026-11"),
    "fundingRate": ("fundingRate/{s}/", "{s}-fundingRate-{ym}.zip", "2022-07", "2026-11"),
    "premium_1m": ("premiumIndexKlines/{s}/1m/", "{s}-1m-{ym}.zip", "2020-11", "2022-12"),
}
FIT_END, FIT_EARLIEST = 20221231, 20200601
TEST = (20230101, 20261130)
CRYPTO_N = 37
HOLDS = (30, 14, 7)  # expected hold in days; hurdle T = ROUND_TRIP / H
SIDE = 0.0007  # each side, each leg
ROUND_TRIP = 4 * SIDE  # per unit of |s|: (g / 2) |s| H > 2 sides x 2 legs x (g / 2) x SIDE
LOOK, MIN_CM_DAYS, MIN_COINS = 7, 30, 5
INTEREST, CLAMP = 0.0001, 0.0005
EIGHT_H, MIN_MS = 8 * 3_600_000, 60_000
MIN_SAMPLES = 240
TDS = 0.01
CHECK_LO, CHECK_HI = 20220701, 20221231


def sym(coin: str) -> str:
    return coin + "USD_PERP"


def month_list(lo: str, hi: str) -> list[str]:
    return [p.strftime("%Y-%m") for p in pd.period_range(lo, hi, freq="M")]


def _download(job: tuple[str, str, str]) -> int:
    kind, coin, ym = job
    f = CM / kind / coin / f"{ym}.zip"
    miss = f.with_suffix(".404")
    if (f.exists() and f.stat().st_size > 0) or miss.exists():
        return 0
    f.parent.mkdir(parents=True, exist_ok=True)
    path, name, _, _ = KINDS[kind]
    for _ in range(3):
        try:
            f.write_bytes(_get(URL + path.format(s=sym(coin)) + name.format(s=sym(coin), ym=ym)))
            return 1
        except OSError as e:
            if getattr(e, "code", None) == 404:
                miss.touch()
                return 0
    return 0


def fetch() -> None:
    jobs = [(k, c, ym) for k, v in KINDS.items() for c in COINS for ym in month_list(v[2], v[3])]
    with ThreadPoolExecutor(16) as ex:
        got = sum(ex.map(_download, jobs))
    print(len(jobs), "names tried,", got, "downloaded", flush=True)


def _csv(z: Path) -> str:
    with zipfile.ZipFile(z) as zf:
        return zf.read(zf.namelist()[0]).decode()


def parse_premium(text: str) -> tuple[np.ndarray, np.ndarray]:
    """(open time in ms, close) of each 1m premium-index candle."""
    df = pd.read_csv(io.StringIO(text), header=None, usecols=[0, 4], dtype=str)
    df = df[df[0].str.isdigit()]
    t = df[0].astype(np.int64).to_numpy()
    t = np.where(t > 10**14, t // 1000, t)
    return t, df[4].astype(np.float64).to_numpy()


def rebuild(t_open: np.ndarray, prem: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Funding rates from 1m premium-index closes by Binance's formula (plan): (settlement time in ms, rate).

    A candle opening in [T - 8h, T) belongs to the settlement at T; weights 1..n in time order within the interval;
    F = P + clamp(I - P, -0.05%, 0.05%); settlements with fewer than MIN_SAMPLES candles are dropped."""
    df = pd.DataFrame({"t": t_open, "p": prem}).drop_duplicates("t").sort_values("t")
    df["T"] = (df["t"] // EIGHT_H + 1) * EIGHT_H
    df["w"] = df.groupby("T").cumcount() + 1.0
    df["wp"] = df["w"] * df["p"]
    g = df.groupby("T").agg(n=("p", "size"), wp=("wp", "sum"), w=("w", "sum"))
    g = g[g["n"] >= MIN_SAMPLES]
    p = (g["wp"] / g["w"]).to_numpy()
    return g.index.to_numpy(dtype=np.int64), p + np.clip(INTEREST - p, -CLAMP, CLAMP)


def build() -> None:
    import binance_um as um

    dd, dc, dv = [], [], []
    fs, ft, fr = [], [], []
    rs, rt, rr = [], [], []
    for coin in COINS:
        for z in sorted((CM / "klines_1d" / coin).glob("*.zip")):
            for day, close, _ in um.parse_klines(_csv(z)):
                dd.append(day)
                dc.append(coin)
                dv.append(close)
        for z in sorted((CM / "fundingRate" / coin).glob("*.zip")):
            for t, r in um.parse_funding(_csv(z)):
                fs.append(coin)
                ft.append(t)
                fr.append(r)
        parts = [parse_premium(_csv(z)) for z in sorted((CM / "premium_1m" / coin).glob("*.zip"))]
        if parts:
            bt, br = rebuild(np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]))
            rs += [coin] * len(bt)
            rt += list(bt)
            rr += list(br)
    np.savez_compressed(CM / "cm_daily.npz", day=np.array(dd, dtype=np.int64), sym=np.array(dc), close=np.array(dv))
    for name, ss, ts, vs in (("cm_funding_real", fs, ft, fr), ("cm_funding_rebuilt", rs, rt, rr)):
        np.savez_compressed(CM / f"{name}.npz", sym=np.array(ss), time=np.array(ts, dtype=np.int64), rate=np.array(vs))
    print("daily", len(dd), len(set(dc)), "real", len(ft), len(set(fs)), "rebuilt", len(rt), len(set(rs)))


def combined_cm_funding(real: Any, reb: Any) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rebuilt rates before each coin's first real funding file month, real rates from then on."""
    s, t, r = [real["sym"]], [real["time"]], [real["rate"]]
    for coin in np.unique(reb["sym"]):
        have = real["time"][real["sym"] == coin]
        first = int(have.min()) if len(have) else np.iinfo(np.int64).max
        start = pd.Timestamp(first, unit="ms").to_period("M").start_time.value // 10**6 if len(have) else first
        m = (reb["sym"] == coin) & (reb["time"] < start)
        s.append(reb["sym"][m])
        t.append(reb["time"][m])
        r.append(reb["rate"][m])
    return np.concatenate(s), np.concatenate(t), np.concatenate(r)


def panel() -> dict[str, Any]:
    """Days x coins arrays: CM and USDT perpetual closes, CM close count, funding paid / known / counts."""
    z = np.load(CM / "cm_daily.npz")
    cm = pd.DataFrame({"day": z["day"], "sym": z["sym"], "close": z["close"]}).drop_duplicates(["day", "sym"])
    cmc = cm.pivot(index="day", columns="sym", values="close")
    udays, usyms, uclose, _ = c12.perp_panel()
    coins = [c for c in COINS if c in cmc.columns and c + "USDT" in usyms]
    days = udays[udays >= int(cmc.index.min())]
    cm_close = cmc.reindex(index=days, columns=coins).to_numpy(dtype=np.float64)
    ucol = {s: i for i, s in enumerate(usyms)}
    row0 = int(np.searchsorted(udays, days[0]))
    um_close = uclose[row0 : row0 + len(days)][:, [ucol[c + "USDT"] for c in coins]]
    uf = np.load(c12.UM / "funding.npz")
    usym = np.array([s[:-4] if s.endswith("USDT") else s for s in uf["sym"]])
    up, uk, un = c12.funding_arrays(days, coins, usym, uf["time"], uf["rate"])
    s, t, r = combined_cm_funding(np.load(CM / "cm_funding_real.npz"), np.load(CM / "cm_funding_rebuilt.npz"))
    cp, ck, cn = c12.funding_arrays(days, coins, s, t, r)
    return {"days": days, "coins": coins, "cm_close": cm_close, "um_close": um_close, "um_paid": up,
            "um_known": uk, "um_count": un, "cm_paid": cp, "cm_known": ck, "cm_count": cn}  # fmt: skip


def roll(x: np.ndarray, how: str) -> np.ndarray:
    r = pd.DataFrame(x).rolling(LOOK, min_periods=LOOK)
    return np.asarray((r.sum() if how == "sum" else r.min()).to_numpy())


def eligible(p: dict[str, Any]) -> np.ndarray:
    seen = np.cumsum(np.isfinite(p["cm_close"]), axis=0)
    cover = (roll(p["um_count"], "min") >= 1) & (roll(p["cm_count"], "min") >= 1)
    both = np.isfinite(p["cm_close"]) & np.isfinite(p["um_close"])
    return np.asarray(both & (seen >= MIN_CM_DAYS) & cover, dtype=bool)


def spread(p: dict[str, Any]) -> np.ndarray:
    """s = f_UM - f_CM: mean daily funding over days t - 6 .. t, known at day t's close."""
    return np.asarray((roll(p["um_known"], "sum") - roll(p["cm_known"], "sum")) / LOOK)


def positions(s: np.ndarray, ok: np.ndarray, hurdle: float) -> np.ndarray:
    """Direction decided at each day's close (+1 short USDT / long CM, -1 the reverse, 0 flat), with the plan's
    hysteresis: enter above T, stay while the sign holds and |s| > T / 2."""
    n, k = s.shape
    pos = np.zeros((n, k))
    cur = np.zeros(k)
    for t in range(n):
        st = np.where(ok[t] & np.isfinite(s[t]), s[t], np.nan)
        sign = np.sign(np.nan_to_num(st))
        mag = np.abs(np.nan_to_num(st))
        stay = (cur != 0) & (sign == cur) & (mag > hurdle / 2) & ok[t]
        enter = mag > hurdle
        cur = np.where(stay, cur, np.where(enter & ok[t], sign, 0.0))
        pos[t] = cur
    return pos


def leg_weights(pos: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Signed weights (USDT leg, CM leg) held over each day's return: day t's decision earns day t + 2."""
    n_held = (pos != 0).sum(axis=1, keepdims=True)
    w = np.where(n_held > 0, pos / (2.0 * np.maximum(n_held, 1)), 0.0)
    held = np.zeros_like(w)
    held[2:] = w[:-2]
    return -held, held


def rets(close: np.ndarray) -> np.ndarray:
    r = np.full_like(close, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        r[1:] = close[1:] / close[:-1] - 1.0
    return np.where(np.isfinite(r), r, 0.0)


def book(p: dict[str, Any], w_um: np.ndarray, w_cm: np.ndarray, scale: float = 1.0) -> dict[str, np.ndarray]:
    """Daily returns on gross notional: net of costs, gross, funding part, price part, costs and TDS on sales."""
    r_um, r_cm = rets(p["um_close"]), rets(p["cm_close"])
    fund = (-w_um * p["um_paid"] - w_cm * p["cm_paid"]).sum(axis=1)
    price = (w_um * r_um + w_cm * r_cm).sum(axis=1)
    cost, sales = np.zeros(len(w_um)), np.zeros(len(w_um))
    for w, r in ((w_um, r_um), (w_cm, r_cm)):
        nxt = np.vstack([w[1:], np.zeros((1, w.shape[1]))])
        cost += (np.abs(nxt - w) + np.abs(w * r)).sum(axis=1)
        sales += (np.maximum(0.0, w - nxt) + np.maximum(0.0, w * r)).sum(axis=1)
    gross = fund + price
    return {"net": gross - cost * SIDE * scale, "gross": gross, "fund": fund, "price": price,
            "tds": sales * TDS}  # fmt: skip


def fit_start(days: np.ndarray, ok: np.ndarray) -> int:
    n = ok.sum(axis=1)
    first = int(days[int(np.argmax(n >= MIN_COINS))])
    nxt = (pd.Timestamp(str(first)) + pd.offsets.MonthBegin(1)).strftime("%Y%m%d")
    return max(FIT_EARLIEST, int(nxt))


def data_check(p: dict[str, Any]) -> dict[str, Any]:
    real, reb = np.load(CM / "cm_funding_real.npz"), np.load(CM / "cm_funding_rebuilt.npz")
    lo = pd.Timestamp(str(CHECK_LO)).value // 10**6
    hi = (pd.Timestamp(str(CHECK_HI)) + pd.Timedelta(days=1)).value // 10**6
    a = pd.DataFrame({"sym": real["sym"], "T": np.round(real["time"] / MIN_MS).astype(np.int64) * MIN_MS,
                      "real": real["rate"]})  # fmt: skip
    b = pd.DataFrame({"sym": reb["sym"], "T": reb["time"], "rebuilt": reb["rate"]})
    m = a.merge(b, on=["sym", "T"])
    m = m[(m["T"] > lo) & (m["T"] <= hi)]
    corr = float(np.corrcoef(m["real"], m["rebuilt"])[0, 1])
    per = {c: {"n": len(g), "corr": float(np.corrcoef(g["real"], g["rebuilt"])[0, 1])}
           for c, g in m.groupby("sym") if len(g) > 10}  # fmt: skip
    days, coins = p["days"], p["coins"]
    _, kr, nr = c12.funding_arrays(days, coins, real["sym"], real["time"], real["rate"])
    _, kb, nb = c12.funding_arrays(days, coins, reb["sym"], reb["time"], reb["rate"])
    full = (roll(nr, "min") >= 1) & (roll(nb, "min") >= 1)
    sel = full & ((days >= CHECK_LO) & (days <= CHECK_HI))[:, None]
    c7 = float(np.corrcoef(roll(kr, "sum")[sel], roll(kb, "sum")[sel])[0, 1])
    ok = eligible(p)
    start = fit_start(days, ok)
    fit = (days >= start) & (days <= FIT_END)
    n_ok = ok[fit].sum(axis=1)
    share = float((n_ok >= MIN_COINS).mean())
    res = {"settlements_compared": len(m), "coins_compared": int(m["sym"].nunique()), "corr_per_settlement": corr,
           "mean_error": float((m["rebuilt"] - m["real"]).mean()),
           "mean_abs_error": float((m["rebuilt"] - m["real"]).abs().mean()),
           "real_mean": float(m["real"].mean()), "rebuilt_mean": float(m["rebuilt"].mean()),
           "share_exact_within_1e-6": float(((m["rebuilt"] - m["real"]).abs() < 1e-6).mean()),
           "corr_7day_mean": c7, "corr_per_coin": per, "fit_start": start, "fit_days": int(fit.sum()),
           "share_fit_days_5_coins": share, "eligible_min": int(n_ok.min()), "eligible_median": float(np.median(n_ok)),
           "eligible_by_coin_fit_days": {c: int(ok[fit, j].sum()) for j, c in enumerate(coins)},
           "passes_rebuild": bool(corr > 0.8), "passes_coverage": bool(share >= 0.8)}  # fmt: skip
    res["passes"] = bool(res["passes_rebuild"] and res["passes_coverage"])
    return res


def check_notes() -> dict[str, Any]:
    """Why the pooled rebuild correlation is low: duplicate rows in some real files, and the few settlements where the
    rebuild misses most. Descriptive only; the data check's verdict stands as recorded."""
    real, reb = np.load(CM / "cm_funding_real.npz"), np.load(CM / "cm_funding_rebuilt.npz")
    lo = pd.Timestamp(str(CHECK_LO)).value // 10**6
    hi = (pd.Timestamp(str(CHECK_HI)) + pd.Timedelta(days=1)).value // 10**6
    a = pd.DataFrame({"sym": real["sym"], "T": np.round(real["time"] / MIN_MS).astype(np.int64) * MIN_MS,
                      "real": real["rate"]})  # fmt: skip
    dup = a[a.duplicated(["sym", "T"], keep=False)].groupby("sym").size()
    b = pd.DataFrame({"sym": reb["sym"], "T": reb["time"], "rebuilt": reb["rate"]})
    m = a.drop_duplicates(["sym", "T"]).merge(b, on=["sym", "T"])
    m = m[(m["T"] > lo) & (m["T"] <= hi)].copy()
    m["err"] = m["rebuilt"] - m["real"]
    big = m.reindex(m["err"].abs().sort_values(ascending=False).index).head(10)
    per = m.groupby("sym").apply(lambda g: float(np.corrcoef(g["real"], g["rebuilt"])[0, 1]) if len(g) > 10 else None)
    per = per.dropna()
    q99 = m["err"].abs().quantile(0.99)
    keep = m[m["err"].abs() <= q99]
    return {"real_rows_duplicated_by_coin": {k: int(v) for k, v in dup.items()},
            "corr_per_settlement_duplicates_dropped": float(np.corrcoef(m["real"], m["rebuilt"])[0, 1]),
            "settlements": len(m), "median_corr_per_coin": float(per.median()),
            "coins_corr_below_0.8": {k: float(v) for k, v in per.items() if v < 0.8},
            "corr_without_largest_1pct_errors": float(np.corrcoef(keep["real"], keep["rebuilt"])[0, 1]),
            "largest_errors": [{"coin": r.sym, "utc": str(pd.Timestamp(int(r.T), unit="ms")), "real": float(r.real),
                                "rebuilt": float(r.rebuilt)} for r in big.itertuples()]}  # fmt: skip


def describe(
    p: dict[str, Any], w_um: np.ndarray, w_cm: np.ndarray, pos: np.ndarray, lo: int, hi: int
) -> dict[str, Any]:
    days = p["days"]
    b = book(p, w_um, w_cm)
    m, g = monthly(days, b["gross"], lo, hi)
    _, f = monthly(days, b["fund"], lo, hi)
    _, pr = monthly(days, b["price"], lo, hi)
    sel = (days >= lo) & (days <= hi)
    held = (w_cm[sel] != 0).sum(axis=1)
    d = np.sign(w_cm[sel])
    turn = float(np.abs(np.diff(w_um, axis=0)).sum(axis=1)[sel[1:]].sum() * 2 / max(1, sel.sum()) * 365)
    by_coin = {c: float(monthly(days, (-w_um[:, [j]] * p["um_paid"][:, [j]] - w_cm[:, [j]] * p["cm_paid"][:, [j]]
                                       + w_um[:, [j]] * rets(p["um_close"])[:, [j]]
                                       + w_cm[:, [j]] * rets(p["cm_close"])[:, [j]]).sum(axis=1), lo, hi)[1].mean()
                     * 12) for j, c in enumerate(p["coins"]) if (w_cm[sel, j] != 0).any()}  # fmt: skip
    net_tds = b["net"] - b["tds"]
    return {"before_costs": summarise(m, g), "funding_part_ann": float(f.mean() * 12),
            "price_part_ann": float(pr.mean() * 12), "avg_coins_held_all_days": float(held.mean()),
            "avg_coins_held_invested_days": float(held[held > 0].mean()) if (held > 0).any() else 0.0,
            "share_days_invested": float((held > 0).mean()), "turnover_a_year_both_legs": turn,
            "share_held_short_usdt_long_cm": float((d > 0).sum() / max(1, (d != 0).sum())),
            "ann_return_by_coin_gross": by_coin,
            "after_tax_30pct_positive_weeks": summarise(m, c12.after_tax(days, b["net"], lo, hi)),
            "after_tax_30pct_and_tds_lost": summarise(m, c12.after_tax(days, net_tds, lo, hi)),
            "tds_drag_ann": float(monthly(days, b["tds"], lo, hi)[1].mean() * 12)}  # fmt: skip


def run(stage: str) -> None:
    if stage in ("fetch", "build"):
        {"fetch": fetch, "build": build}[stage]()
        return
    if stage == "notes":
        OUT.mkdir(parents=True, exist_ok=True)
        notes = check_notes()
        (OUT / "data_check_notes.json").write_text(json.dumps(notes, indent=1))
        print({k: v for k, v in notes.items() if k != "largest_errors"})
        return
    p = panel()
    days = p["days"]
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(p)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print({k: v for k, v in res.items() if not isinstance(v, dict)})
        return
    chk = json.loads((OUT / "data_check.json").read_text())
    if not chk["passes"]:
        raise SystemExit("data check failed")
    fit = (chk["fit_start"], FIT_END)
    ok, s = eligible(p), spread(p)
    btc = p["coins"].index("BTC")
    w = {}
    for h in HOLDS:
        pos = positions(s, ok, ROUND_TRIP / h)
        bpos = np.zeros_like(pos)
        bpos[:, btc] = positions(s[:, [btc]], ok[:, [btc]], ROUND_TRIP / h)[:, 0]
        w[f"H{h}"] = (*leg_weights(pos), pos)
        w[f"btc_H{h}"] = (*leg_weights(bpos), bpos)
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(fit), "grid": {}}
        for h in HOLDS:
            name = f"H{h}"
            wu, wc, pos = w[name]
            mm, r = monthly(days, book(p, wu, wc)["net"], *fit)
            sm = summarise(mm, r)
            o = {**sm, "hurdle_per_day": ROUND_TRIP / h, **describe(p, wu, wc, pos, *fit), "qualifies": qualifies(sm)}
            bu, bc, _ = w["btc_" + name]
            o["bitcoin_only"] = summarise(*monthly(days, book(p, bu, bc)["net"], *fit))
            out["grid"][name] = o
            yrs = f"{sm['years_up']}/{sm['years']}"
            print(name, f"{sm['ann_return']:.4f} t {sm['t_nw']:.2f} sh {sm['sharpe']:.2f} {yrs}",
                  f"gross {o['before_costs']['ann_return']:.4f} fund {o['funding_part_ann']:.4f}",
                  f"price {o['price_part_ann']:.4f} coins {o['avg_coins_held_all_days']:.1f}",
                  f"inv {o['share_days_invested']:.2f}", f"btc {o['bitcoin_only']['ann_return']:.4f}",
                  o["qualifies"])  # fmt: skip
        good = [k for k, v in out["grid"].items() if v["qualifies"]]
        out["frozen"] = max(good, key=lambda k: out["grid"][k]["sharpe"]) if good else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print("frozen", out["frozen"])
        return
    f = json.loads((OUT / "fit.json").read_text())
    name = f["frozen"]
    if name is None:
        raise SystemExit("nothing qualified on the fit; no test")
    if (OUT / "test_spread.json").exists():
        raise SystemExit("the test has already been run once")
    wu, wc, pos = w[name]
    m, r = monthly(days, book(p, wu, wc)["net"], *TEST)
    _, r15 = monthly(days, book(p, wu, wc, scale=1.5)["net"], *TEST)
    _, r2 = monthly(days, book(p, wu, wc, scale=2.0)["net"], *TEST)
    res = {"idea": "cm_vs_usdt_funding_spread", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, 0.05 / CRYPTO_N), "costs_x2": summarise(m, r2)["ann_return"],
           **describe(p, wu, wc, pos, *TEST)}  # fmt: skip
    half = len(m) // 2
    res["halves"] = [summarise(m[:half], r[:half]), summarise(m[half:], r[half:])]
    bu, bc, _ = w["btc_" + name]
    res["bitcoin_only"] = summarise(*monthly(days, book(p, bu, bc)["net"], *TEST))
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_spread.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(name, f"{res['ann_return']:.4f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f}",
          f"boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
