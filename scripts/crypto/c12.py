"""Crypto round C12: cash-and-carry funding harvest on Binance USDT perpetuals, long spot and short perpetual
(docs/crypto/C12_plan.md)."""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any

import c1
import c6
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C12"
UM = c1.ROOT / "data" / "crypto" / "binance_um"
FIT = (20200101, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 29
GRID = (0.10, 0.20, 0.30)
TOP, MIN_DAYS, LOOK, MIN_COINS = 30, 90, 30, 15
SPOT_SIDE, PERP_SIDE = 0.003, 0.0007  # each side, on each leg's change in weight
TAX = 0.30
DAY_MS, MIN_MS = 86_400_000, 60_000


def epoch_days(days: np.ndarray) -> np.ndarray:
    d = pd.to_datetime(days.astype(str), format="%Y%m%d")
    return np.asarray((d - pd.Timestamp("1970-01-01")).days, dtype=np.int64)


def perp_panel() -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray]:
    z = np.load(UM / "daily.npz")
    df = pd.DataFrame({"day": z["day"], "sym": z["sym"], "close": z["close"], "qvol": z["qvol"]})
    df = df.drop_duplicates(["day", "sym"])
    close = df.pivot(index="day", columns="sym", values="close")
    qvol = df.pivot(index="day", columns="sym", values="qvol")
    full = pd.date_range(pd.to_datetime(str(close.index.min())), pd.to_datetime(str(close.index.max())), freq="D")
    idx = np.array([int(x.strftime("%Y%m%d")) for x in full])
    return (idx, list(close.columns), close.reindex(idx).to_numpy(dtype=np.float64),
            qvol.reindex(idx).to_numpy(dtype=np.float64))  # fmt: skip


def spot_pair(perp: str, spot: set[str]) -> str | None:
    if perp in spot:
        return perp
    for pre in ("1000000", "1000"):
        if perp.startswith(pre) and perp[len(pre) :] in spot:
            return perp[len(pre) :]
    return None


def spot_aligned(days: np.ndarray, psyms: list[str]) -> np.ndarray:
    """Spot closes on the perpetual panel's days and columns; NaN where a perpetual has no spot pair."""
    sd, ssyms, sc, _ = c6.panel()
    col = {s: i for i, s in enumerate(ssyms)}
    row = {int(d): i for i, d in enumerate(sd)}
    out = np.full((len(days), len(psyms)), np.nan)
    rows = np.array([row.get(int(d), -1) for d in days])
    have = rows >= 0
    for j, p in enumerate(psyms):
        s = spot_pair(p, set(col))
        if s is not None:
            out[have, j] = sc[rows[have], col[s]]
    return out


def funding_arrays(
    days: np.ndarray, psyms: list[str], sym: np.ndarray, t_ms: np.ndarray, rate: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(paid, known, count), each (days x symbols).

    paid[d]: funding settled after 00:00 UTC of day d and up to 00:00 UTC of day d + 1 (what a position held over day
    d's close-to-close return collects). known[d], count[d]: sum and number of rates settled at or after 00:00 UTC of
    day d and before 00:00 UTC of day d + 1 (so a sum over days t - 29 .. t is what is known at day t's close).
    """
    n, k = len(days), len(psyms)
    e0 = int(epoch_days(days[:1])[0])
    col = {s: i for i, s in enumerate(psyms)}
    keep = np.array([s in col for s in sym], dtype=bool)
    tm = np.round(t_ms[keep] / MIN_MS).astype(np.int64) * MIN_MS
    j = np.array([col[s] for s in sym[keep]], dtype=np.int64)
    r = rate[keep]
    paid, known, count = np.zeros((n, k)), np.zeros((n, k)), np.zeros((n, k))
    dp = -(-tm // DAY_MS) - 1 - e0  # ceil(t / day) - 1: a settlement at exactly 00:00 belongs to the day before
    dk = tm // DAY_MS - e0
    for d, arr, cnt in ((dp, paid, None), (dk, known, count)):
        ok = (d >= 0) & (d < n)
        np.add.at(arr, (d[ok], j[ok]), r[ok])
        if cnt is not None:
            np.add.at(cnt, (d[ok], j[ok]), 1.0)
    return paid, known, count


def sundays(days: np.ndarray) -> list[int]:
    return [t for t in range(len(days)) if date(days[t] // 10000, days[t] // 100 % 100, days[t] % 100).weekday() == 6]


def eligible(syms: list[str], pclose: np.ndarray, sclose: np.ndarray) -> np.ndarray:
    """(days x symbols) mask of rule 1 of the plan, at each day's close."""
    ex = c6.excluded(syms)
    seen = np.cumsum(np.isfinite(pclose), axis=0)
    hi30 = pd.DataFrame(pclose).rolling(30, min_periods=20).max().to_numpy()
    lo30 = pd.DataFrame(pclose).rolling(30, min_periods=20).min().to_numpy()
    with np.errstate(invalid="ignore"):
        pegged = (lo30 >= 0.98) & (hi30 <= 1.02)
    return np.asarray(~ex & ~pegged & (seen >= MIN_DAYS) & np.isfinite(pclose) & np.isfinite(sclose), dtype=bool)


def trailing(known: np.ndarray) -> np.ndarray:
    """Annualised sum of funding settled in the 30 days before each day's close."""
    return np.asarray(pd.DataFrame(known).rolling(LOOK, min_periods=LOOK).sum().to_numpy() * 365.0 / LOOK)


def books(
    days: np.ndarray, syms: list[str], pclose: np.ndarray, pqvol: np.ndarray, sclose: np.ndarray, known: np.ndarray
) -> dict[str, np.ndarray]:
    """Weights per coin (same on both legs) for each hurdle, plus a Bitcoin-only book for each hurdle."""
    n, k = pclose.shape
    ok = eligible(syms, pclose, sclose)
    medv = pd.DataFrame(pqvol).rolling(30, min_periods=20).median().to_numpy()
    fund = trailing(known)
    btc = syms.index("BTCUSDT") if "BTCUSDT" in syms else -1
    out = {f"H{int(h * 100)}": np.zeros((n, k)) for h in GRID}
    out |= {f"btc_H{int(h * 100)}": np.zeros((n, k)) for h in GRID}
    for t in sundays(days):
        cand = np.where(ok[t] & np.isfinite(medv[t]) & np.isfinite(fund[t]))[0]
        uni = cand[np.argsort(-medv[t, cand], kind="stable")[:TOP]]
        for h in GRID:
            pick = uni[fund[t, uni] > h]
            if len(pick):
                out[f"H{int(h * 100)}"][t + 2 : t + 9, pick] = 1.0 / len(pick)
            if btc >= 0 and ok[t, btc] and np.isfinite(fund[t, btc]) and fund[t, btc] > h:
                out[f"btc_H{int(h * 100)}"][t + 2 : t + 9, btc] = 1.0
    return out


def legs(pclose: np.ndarray, sclose: np.ndarray, paid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per coin-day basis return (spot minus perpetual) and funding; zero where either leg lacks a close."""
    rs, rp = np.full_like(pclose, np.nan), np.full_like(pclose, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        rs[1:] = sclose[1:] / sclose[:-1] - 1.0
        rp[1:] = pclose[1:] / pclose[:-1] - 1.0
    good = np.isfinite(rs) & np.isfinite(rp)
    return np.where(good, rs - rp, 0.0), np.where(good, paid, 0.0)


def daily(basis: np.ndarray, fund: np.ndarray, w: np.ndarray, scale: float = 1.0, gross: bool = False) -> np.ndarray:
    out = (w * (basis + fund)).sum(axis=1)
    if not gross:
        change = np.abs(np.diff(np.vstack([np.zeros((1, w.shape[1])), w]), axis=0)).sum(axis=1)
        cost = np.zeros(len(w))
        cost[:-1] = change[1:] * (SPOT_SIDE + PERP_SIDE) * scale
        out = out - cost
    return np.asarray(out, dtype=np.float64)


def after_tax(days: np.ndarray, r: np.ndarray, lo: int, hi: int) -> np.ndarray:
    """Monthly returns after 30% of each positive holding week (Tuesday to Monday), no relief for losing weeks."""
    sel = np.where((days >= lo) & (days <= hi))[0]
    d = pd.to_datetime(days[sel].astype(str), format="%Y%m%d") - pd.Timedelta(days=1)
    iso = d.isocalendar()
    key = (iso["year"].to_numpy() * 100 + iso["week"].to_numpy()).astype(np.int64)
    booked = np.zeros(len(sel))
    for wk in np.unique(key):
        idx = np.where(key == wk)[0]
        g = float(np.prod(1.0 + r[sel][idx]) - 1.0)
        booked[idx[-1]] = g * (1 - TAX) if g > 0 else g
    return np.asarray(monthly(days[sel], booked, lo, hi)[1], dtype=np.float64)


def describe(days: np.ndarray, basis: np.ndarray, fund: np.ndarray, w: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    m, g = monthly(days, daily(basis, fund, w, gross=True), lo, hi)
    _, f = monthly(days, (w * fund).sum(axis=1), lo, hi)
    _, b = monthly(days, (w * basis).sum(axis=1), lo, hi)
    sel = (days >= lo) & (days <= hi)
    held = (w[sel] > 0).sum(axis=1)
    turnover = float(np.abs(np.diff(w, axis=0)).sum(axis=1)[sel[1:]].sum() / max(1, sel.sum()) * 365)
    return {"before_costs": summarise(m, g), "funding_part_ann": float(f.mean() * 12),
            "basis_part_ann": float(b.mean() * 12), "avg_coins_held": float(held.mean()),
            "share_days_invested": float((held > 0).mean()), "turnover_a_year_one_leg": turnover,
            "coins_ever_held": int((w[sel] > 0).any(axis=0).sum()),
            "after_tax_30pct_positive_weeks": summarise(m, after_tax(days, daily(basis, fund, w), lo, hi))}  # fmt: skip


def data_check(
    days: np.ndarray, syms: list[str], pclose: np.ndarray, sclose: np.ndarray, count: np.ndarray
) -> dict[str, Any]:
    ok = eligible(syms, pclose, sclose)
    btc = syms.index("BTCUSDT")
    cnt30 = pd.Series(count[:, btc]).rolling(LOOK, min_periods=1).sum().to_numpy()
    sun = [t for t in sundays(days) if FIT[0] <= days[t] <= FIT[1]]
    btc_ok = np.array([np.isfinite(pclose[t, btc]) and cnt30[t] > 0 for t in sun])
    n_elig = np.array([int(ok[t].sum()) for t in sun])
    share_btc = float(btc_ok.mean())
    share_coins = float((n_elig >= MIN_COINS).mean())
    return {"fit_sundays": len(sun), "share_btc_funding_and_candle": share_btc,
            "share_15_eligible_with_spot": share_coins, "eligible_min": int(n_elig.min()),
            "eligible_median": float(np.median(n_elig)), "first_sunday_with_15": int(days[sun[int(np.argmax(
                n_elig >= MIN_COINS))]]), "passes": bool(share_btc >= 0.9 and share_coins >= 0.9)}  # fmt: skip


def load() -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    days, syms, pclose, pqvol = perp_panel()
    sclose = spot_aligned(days, syms)
    z = np.load(UM / "funding.npz")
    paid, known, count = funding_arrays(days, syms, z["sym"], z["time"], z["rate"])
    return days, syms, pclose, pqvol, sclose, paid, known, count


def run(stage: str) -> None:
    days, syms, pclose, pqvol, sclose, paid, known, count = load()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, syms, pclose, sclose, count)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    w = books(days, syms, pclose, pqvol, sclose, known)
    basis, fund = legs(pclose, sclose, paid)
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for h in GRID:
            name = f"H{int(h * 100)}"
            m, r = monthly(days, daily(basis, fund, w[name]), *FIT)
            s = summarise(m, r)
            out["grid"][name] = {**s, **describe(days, basis, fund, w[name], *FIT), "qualifies": qualifies(s)}
            mb, rb = monthly(days, daily(basis, fund, w["btc_" + name]), *FIT)
            out["grid"][name]["bitcoin_only"] = summarise(mb, rb)
            o = out["grid"][name]
            print(name, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} sh {s['sharpe']:.2f} {s['years_up']}/{s['years']}",
                  f"gross {o['before_costs']['ann_return']:.3f} fund {o['funding_part_ann']:.3f}",
                  f"basis {o['basis_part_ann']:.3f} coins {o['avg_coins_held']:.1f} inv {o['share_days_invested']:.2f}",
                  f"btc {o['bitcoin_only']['ann_return']:.3f}", o["qualifies"])  # fmt: skip
        ok = [k for k, v in out["grid"].items() if v["qualifies"]]
        out["frozen"] = max(ok, key=lambda k: out["grid"][k]["sharpe"]) if ok else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print("frozen", out["frozen"])
        return
    f = json.loads((OUT / "fit.json").read_text())
    name = f["frozen"]
    if name is None:
        raise SystemExit("nothing qualified on the fit; no test")
    bar = 0.05 / CRYPTO_N
    m, r = monthly(days, daily(basis, fund, w[name]), *TEST)
    _, r15 = monthly(days, daily(basis, fund, w[name], scale=1.5), *TEST)
    res = {"idea": "carry", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, bar), **describe(days, basis, fund, w[name], *TEST)}  # fmt: skip
    mb, rb = monthly(days, daily(basis, fund, w["btc_" + name]), *TEST)
    res["bitcoin_only"] = summarise(mb, rb)
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_carry.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(name, f"{res['ann_return']:.3f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f}",
          f"boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
