"""Crypto round C17: one pre-registered five-signal ensemble on Binance USDT perpetuals (funding, momentum skipping a
day, 7-day return, 30-day volatility, volume shock), long the top 10 and short the bottom 10, market neutral,
perpetuals only (docs/crypto/C17_plan.md)."""

from __future__ import annotations

import json
import sys
from typing import Any

import c1
import c6
import c14
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C17"
FIT = (20200601, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 32
NAMES = ("funding", "mom30_skip1", "ret7", "vol30", "volume_shock")
TOP, PICK, MIN_DAYS, VOL_LOOK, MIN_SCORED, MIN_ELIGIBLE, MIN_SETTLE = 50, 10, 90, 30, 20, 40, 14


def eligible(syms: list[str], pclose: np.ndarray) -> np.ndarray:
    """(days x symbols) mask of rule 1 of the plan, at each day's close."""
    ex = c6.excluded(syms)
    seen = np.cumsum(np.isfinite(pclose), axis=0)
    hi30 = pd.DataFrame(pclose).rolling(30, min_periods=20).max().to_numpy()
    lo30 = pd.DataFrame(pclose).rolling(30, min_periods=20).min().to_numpy()
    with np.errstate(invalid="ignore"):
        pegged = (lo30 >= 0.98) & (hi30 <= 1.02)
    return np.asarray(~ex & ~pegged & (seen >= MIN_DAYS) & np.isfinite(pclose), dtype=bool)


def signals(pclose: np.ndarray, pqvol: np.ndarray, known: np.ndarray, count: np.ndarray) -> list[np.ndarray]:
    """The five raw signals (days x symbols), each using data up to day t's close; NaN where not defined."""
    fund = c14.signal(known)
    cnt7 = pd.DataFrame(count).rolling(7, min_periods=7).sum().to_numpy()
    with np.errstate(invalid="ignore"):
        fund = np.where(cnt7 >= MIN_SETTLE, fund, np.nan)
    mom = np.full_like(pclose, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        mom[31:] = pclose[30:-1] / pclose[:-31] - 1.0
        lr = np.full_like(pclose, np.nan)
        lr[1:] = np.log(pclose[1:] / pclose[:-1])
    ret7 = c14.past_return(pclose, 7)
    vol = pd.DataFrame(lr).rolling(30, min_periods=30).std(ddof=1).to_numpy()
    v7 = pd.DataFrame(pqvol).rolling(7, min_periods=7).mean().to_numpy()
    med60 = pd.DataFrame(pqvol).rolling(60, min_periods=50).median().shift(7).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        shock = np.where(med60 > 0, v7 / med60, np.nan)
    return [fund, mom, ret7, vol, shock]


def zscore(x: np.ndarray) -> np.ndarray:
    sd = x.std()
    return np.zeros_like(x) if not sd > 0 else (x - x.mean()) / sd


def scored_coins(
    syms: list[str], pclose: np.ndarray, pqvol: np.ndarray, sig: list[np.ndarray]
) -> tuple[list[np.ndarray], np.ndarray]:
    """For each day, the scored universe coins in universe order (larger volume first); and eligible counts."""
    ok = eligible(syms, pclose)
    medv = pd.DataFrame(pqvol).rolling(VOL_LOOK, min_periods=20).median().to_numpy()
    allfin = np.logical_and.reduce([np.isfinite(s) for s in sig])
    out = []
    for t in range(len(pclose)):
        uni = _universe(ok[t], medv[t])
        out.append(uni[allfin[t, uni]])
    return out, ok.sum(axis=1)


def _universe(ok_t: np.ndarray, medv_t: np.ndarray) -> np.ndarray:
    cand = np.where(ok_t & np.isfinite(medv_t))[0]
    return np.asarray(cand[np.argsort(-medv_t[cand], kind="stable")[:TOP]])


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra, rb = pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy()
    if ra.std() == 0 or rb.std() == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def rank_corrs(sc: list[np.ndarray], sig: list[np.ndarray], pclose: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(days x 5) cross-sectional Spearman correlations of each signal at t with the price return over day t + 1 and
    over day t + 2 (NaN if fewer than MIN_SCORED coins have both)."""
    n = len(pclose)
    rp = np.full_like(pclose, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        rp[1:] = pclose[1:] / pclose[:-1] - 1.0
    r1, r2 = np.full((n, 5), np.nan), np.full((n, 5), np.nan)
    for t in range(n - 2):
        c = sc[t]
        if len(c) < MIN_SCORED:
            continue
        for lag, arr in ((1, r1), (2, r2)):
            y = rp[t + lag, c]
            have = np.isfinite(y)
            if have.sum() < MIN_SCORED:
                continue
            for i in range(5):
                arr[t, i] = spearman(sig[i][t, c][have], y[have])
    return r1, r2


def fit_days(days: np.ndarray) -> np.ndarray:
    """Signal days t with t and t + 1 both in the fit window."""
    sel = np.zeros(len(days), dtype=bool)
    sel[:-1] = (days[:-1] >= FIT[0]) & (days[1:] <= FIT[1])
    return sel


def signs_from(r1: np.ndarray, days: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mean = np.nanmean(r1[fit_days(days)], axis=0)
    return np.where(mean >= 0, 1.0, -1.0), mean


def pick(c: np.ndarray, score: np.ndarray, k: int) -> np.ndarray:
    """+1/PICK on the PICK highest scores, -1/PICK on the PICK lowest; ties to universe order. Cash if too few."""
    w = np.zeros(k)
    if len(c) < MIN_SCORED:
        return w
    w[c[np.argsort(-score, kind="stable")[:PICK]]] = 1.0 / PICK
    w[c[np.argsort(score, kind="stable")[:PICK]]] = -1.0 / PICK
    return w


def books(sc: list[np.ndarray], sig: list[np.ndarray], sgn: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Weights held over each day: the ensemble (days x k) and each signed single signal (5 x days x k).

    A book read at day t's close is traded at day t + 1's close and held over day t + 2 (rule 1)."""
    n = len(sc)
    ens, single = np.zeros((n, k)), np.zeros((5, n, k))
    for t in range(n - 2):
        c = sc[t]
        if len(c) < MIN_SCORED:
            continue
        z = np.vstack([sgn[i] * zscore(sig[i][t, c]) for i in range(5)])
        ens[t + 2] = pick(c, z.mean(axis=0), k)
        for i in range(5):
            single[i, t + 2] = pick(c, z[i], k)
    return ens, single


def describe(days: np.ndarray, price: np.ndarray, fund: np.ndarray, w: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    m, _ = monthly(days, c14.daily(price, fund, w), lo, hi)
    _, g = monthly(days, c14.daily(price, fund, w, gross=True), lo, hi)
    _, f = monthly(days, -(w * fund).sum(axis=1), lo, hi)
    _, p = monthly(days, (w * price).sum(axis=1), lo, hi)
    _, net = monthly(days, c14.daily(price, fund, w), lo, hi)
    _, lng = monthly(days, c14.daily(price, fund, np.where(w > 0, w, 0.0)), lo, hi)
    _, sht = monthly(days, c14.daily(price, fund, np.where(w < 0, w, 0.0)), lo, hi)
    sel = (days >= lo) & (days <= hi)
    held = (w[sel] != 0).sum(axis=1)
    turnover = float(np.abs(np.diff(w, axis=0)).sum(axis=1)[sel[1:]].sum() / max(1, sel.sum()) * 365)
    return {"before_costs": summarise(m, g), "funding_part_ann": float(f.mean() * 12),
            "price_part_ann": float(p.mean() * 12), "avg_coins_held": float(held.mean()),
            "share_days_invested": float((held > 0).mean()), "turnover_a_year_gross": turnover,
            "coins_ever_held": int((w[sel] != 0).any(axis=0).sum()),
            "long_side": summarise(m, lng), "short_side": summarise(m, sht),
            "after_tax_30pct_positive_months": summarise(m, c14.after_tax(net))}  # fmt: skip


def data_check(days: np.ndarray, sc: list[np.ndarray], n_elig: np.ndarray) -> dict[str, Any]:
    sel = (days >= FIT[0]) & (days <= FIT[1])
    tsel = (days >= TEST[0]) & (days <= TEST[1])
    e = n_elig[sel]
    ns = np.array([len(c) for c in sc])
    share = float((e >= MIN_ELIGIBLE).mean())
    return {"fit_days": int(sel.sum()), "share_fit_days_40_eligible": share, "eligible_min": int(e.min()),
            "eligible_median": float(np.median(e)), "first_fit_day_with_40": int(days[sel][np.argmax(
                e >= MIN_ELIGIBLE)]) if (e >= MIN_ELIGIBLE).any() else None,
            "scored_median_fit": float(np.median(ns[sel])), "share_fit_days_20_scored": float(
                (ns[sel] >= MIN_SCORED).mean()), "test_eligible_median": float(np.median(n_elig[tsel])),
            "scored_median_test": float(np.median(ns[tsel])), "passes": bool(share >= 0.9)}  # fmt: skip


def load() -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    return c14.load()


def run(stage: str) -> None:
    days, syms, pclose, pqvol, paid, known, count = load()
    sig = signals(pclose, pqvol, known, count)
    sc, n_elig = scored_coins(syms, pclose, pqvol, sig)
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, sc, n_elig)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    price, fund = c14.legs(pclose, paid)
    k = len(syms)
    if stage == "fit":
        r1, r2 = rank_corrs(sc, sig, pclose)
        sgn, mean1 = signs_from(r1, days)
        mean2 = np.nanmean(r2[fit_days(days)], axis=0)
        ens, single = books(sc, sig, sgn, k)
        m, r = monthly(days, c14.daily(price, fund, ens), *FIT)
        sm = summarise(m, r)
        per: dict[str, Any] = {}
        daily_single = []
        sel = (days >= FIT[0]) & (days <= FIT[1])
        for i, name in enumerate(NAMES):
            _, ri = monthly(days, c14.daily(price, fund, single[i]), *FIT)
            _, gi = monthly(days, c14.daily(price, fund, single[i], gross=True), *FIT)
            si, sg = summarise(m, ri), summarise(m, gi)
            daily_single.append(c14.daily(price, fund, single[i])[sel])
            per[name] = {"sign": float(sgn[i]), "fit_rank_corr_next_day": float(mean1[i]),
                         "fit_rank_corr_day_t_plus_2": float(mean2[i]), "sharpe_after_costs": si["sharpe"],
                         "ann_return_after_costs": si["ann_return"], "t_nw_after_costs": si["t_nw"],
                         "sharpe_before_costs": sg["sharpe"], "ann_return_before_costs": sg["ann_return"]}  # fmt: skip
        cm = np.corrcoef(np.vstack(daily_single))
        rho = float(cm[np.triu_indices(5, 1)].mean())
        s_mean = float(np.mean([per[x]["sharpe_after_costs"] for x in NAMES]))
        out: dict[str, Any] = {
            "fit": list(FIT),
            "signs": [float(x) for x in sgn],
            "signals": per,
            "single_book_daily_corr": cm.round(3).tolist(),
            "avg_pairwise_corr": rho,
            "ceiling_s_over_sqrt_rho": s_mean / np.sqrt(rho) if rho > 0 else None,
            "ensemble": {**sm, **describe(days, price, fund, ens, *FIT), "qualifies": qualifies(sm)},
        }
        out["frozen"] = "ensemble" if out["ensemble"]["qualifies"] else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        for name in NAMES:
            p = per[name]
            print(name, p["sign"], f"rho {p['fit_rank_corr_next_day']:.4f}", f"sh {p['sharpe_after_costs']:.2f}",
                  f"gross sh {p['sharpe_before_costs']:.2f}")  # fmt: skip
        e = out["ensemble"]
        print("ensemble", f"{e['ann_return']:.3f} t {e['t_nw']:.2f} sh {e['sharpe']:.2f} {e['years_up']}/{e['years']}",
              f"gross {e['before_costs']['ann_return']:.3f} fund {e['funding_part_ann']:.3f}",
              f"price {e['price_part_ann']:.3f} turnover {e['turnover_a_year_gross']:.0f} rho {rho:.2f}",
              e["qualifies"])  # fmt: skip
        return
    f = json.loads((OUT / "fit.json").read_text())
    if f["frozen"] is None:
        raise SystemExit("nothing qualified on the fit; no test")
    ens, _ = books(sc, sig, np.array(f["signs"]), k)
    m, r = monthly(days, c14.daily(price, fund, ens), *TEST)
    _, r15 = monthly(days, c14.daily(price, fund, ens, scale=1.5), *TEST)
    _, r2 = monthly(days, c14.daily(price, fund, ens, scale=2.0), *TEST)
    half = len(m) // 2
    res = {"idea": "ensemble", "signs": f["signs"], "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, 0.05 / CRYPTO_N), "costs_x2": summarise(m, r2),
           "first_half": summarise(m[:half], r[:half]), "second_half": summarise(m[half:], r[half:]),
           **describe(days, price, fund, ens, *TEST)}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_ensemble.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(f"{res['ann_return']:.3f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f}",
          f"boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
