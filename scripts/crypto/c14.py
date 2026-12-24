"""Crypto round C14: cross-sectional funding factor on Binance USDT perpetuals, long low funding and short high funding,
market neutral, perpetuals only (docs/crypto/C14_plan.md)."""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any

import c1
import c6
import c12
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, newey_west_t, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C14"
FIT = (20200601, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 30
SETTINGS = ("daily", "weekly")
TOP, PICK, MIN_DAYS, VOL_LOOK, SIG_LOOK, MIN_SETTLE, MIN_COINS = 30, 5, 90, 30, 7, 14, 20
PERP_SIDE = 0.0007  # each side, on each perpetual's change in weight
TAX = 0.30


def eligible(syms: list[str], pclose: np.ndarray, count: np.ndarray) -> np.ndarray:
    """(days x symbols) mask of rule 1 of the plan, at each day's close."""
    ex = c6.excluded(syms)
    seen = np.cumsum(np.isfinite(pclose), axis=0)
    hi30 = pd.DataFrame(pclose).rolling(30, min_periods=20).max().to_numpy()
    lo30 = pd.DataFrame(pclose).rolling(30, min_periods=20).min().to_numpy()
    with np.errstate(invalid="ignore"):
        pegged = (lo30 >= 0.98) & (hi30 <= 1.02)
    cnt7 = pd.DataFrame(count).rolling(SIG_LOOK, min_periods=SIG_LOOK).sum().to_numpy()
    with np.errstate(invalid="ignore"):
        enough = cnt7 >= MIN_SETTLE
    return np.asarray(~ex & ~pegged & (seen >= MIN_DAYS) & np.isfinite(pclose) & enough, dtype=bool)


def signal(known: np.ndarray) -> np.ndarray:
    """Mean funding per day over the 7 days up to each day's close (rates settled before 00:00 UTC of day t + 1)."""
    return np.asarray(pd.DataFrame(known).rolling(SIG_LOOK, min_periods=SIG_LOOK).sum().to_numpy() / SIG_LOOK)


def past_return(pclose: np.ndarray, look: int = 7) -> np.ndarray:
    out = np.full_like(pclose, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[look:] = pclose[look:] / pclose[:-look] - 1.0
    return out


def universe(ok_t: np.ndarray, medv_t: np.ndarray) -> np.ndarray:
    cand = np.where(ok_t & np.isfinite(medv_t))[0]
    return np.asarray(cand[np.argsort(-medv_t[cand], kind="stable")[:TOP]])


def long_short(uni: np.ndarray, score_t: np.ndarray, k: int) -> np.ndarray:
    """Weights (+1/PICK on the lowest scores, -1/PICK on the highest); zero if fewer than 2 * PICK scored coins."""
    w = np.zeros(k)
    have = uni[np.isfinite(score_t[uni])]
    if len(have) < 2 * PICK:
        return w
    order = have[np.argsort(score_t[have], kind="stable")]
    w[order[:PICK]] = 1.0 / PICK
    w[order[-PICK:]] = -1.0 / PICK
    return w


def is_sunday(day: int) -> bool:
    return date(day // 10000, day // 100 % 100, day % 100).weekday() == 6


def books(
    days: np.ndarray, syms: list[str], pclose: np.ndarray, pqvol: np.ndarray, known: np.ndarray, count: np.ndarray
) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Weights held over each day for the funding book and the 7-day reversal book, daily and weekly; and the mean
    cross-sectional rank correlation of the funding signal with the 7-day past return on each day (NaN if unscored).

    A book read at day t's close is traded at day t + 1's close and held from day t + 2 (rule 1)."""
    n, k = pclose.shape
    ok = eligible(syms, pclose, count)
    medv = pd.DataFrame(pqvol).rolling(VOL_LOOK, min_periods=20).median().to_numpy()
    sig = signal(known)
    r7 = past_return(pclose)
    out = {f"{b}_{s}": np.zeros((n, k)) for b in ("funding", "reversal") for s in SETTINGS}
    rho = np.full(n, np.nan)
    for t in range(n - 2):
        uni = universe(ok[t], medv[t])
        wf, wr = long_short(uni, sig[t], k), long_short(uni, r7[t], k)
        both = uni[np.isfinite(sig[t, uni]) & np.isfinite(r7[t, uni])]
        if len(both) >= 2 * PICK:
            rho[t] = pd.Series(sig[t, both]).corr(pd.Series(r7[t, both]), method="spearman")
        out["funding_daily"][t + 2], out["reversal_daily"][t + 2] = wf, wr
        if is_sunday(int(days[t])):
            out["funding_weekly"][t + 2 : t + 9], out["reversal_weekly"][t + 2 : t + 9] = wf, wr
    return out, rho


def legs(pclose: np.ndarray, paid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per coin-day perpetual return and funding paid by a long; zero where a close is missing."""
    rp = np.full_like(pclose, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        rp[1:] = pclose[1:] / pclose[:-1] - 1.0
    good = np.isfinite(rp)
    return np.where(good, rp, 0.0), np.where(good, paid, 0.0)


def daily(price: np.ndarray, fund: np.ndarray, w: np.ndarray, scale: float = 1.0, gross: bool = False) -> np.ndarray:
    """Book return per day: longs gain the price move and pay funding; shorts the reverse. Costs on the trade day."""
    out = (w * (price - fund)).sum(axis=1)
    if not gross:
        change = np.abs(np.diff(np.vstack([np.zeros((1, w.shape[1])), w]), axis=0)).sum(axis=1)
        cost = np.zeros(len(w))
        cost[:-1] = change[1:] * PERP_SIDE * scale
        out = out - cost
    return np.asarray(out, dtype=np.float64)


def after_tax(r: np.ndarray) -> np.ndarray:
    """Monthly returns after 30% of each positive month, with no relief for losing months."""
    return np.where(r > 0, r * (1 - TAX), r)


def versus(y: np.ndarray, x: np.ndarray) -> dict[str, float]:
    """Correlation of two monthly series and y's intercept over x (annualised, with a Newey-West t)."""
    b = float(np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1)) if np.var(x) > 0 else 0.0
    e = y - b * x
    return {"corr": float(np.corrcoef(y, x)[0, 1]), "beta": b, "alpha_ann": float(e.mean() * 12),
            "alpha_t_nw": newey_west_t(e)}  # fmt: skip


def describe(
    days: np.ndarray, price: np.ndarray, fund: np.ndarray, w: np.ndarray, wrev: np.ndarray, rho: np.ndarray, lo: int,
    hi: int,
) -> dict[str, Any]:  # fmt: skip
    m, net = monthly(days, daily(price, fund, w), lo, hi)
    _, g = monthly(days, daily(price, fund, w, gross=True), lo, hi)
    _, f = monthly(days, -(w * fund).sum(axis=1), lo, hi)
    _, p = monthly(days, (w * price).sum(axis=1), lo, hi)
    pos, neg = np.where(w > 0, w, 0.0), np.where(w < 0, w, 0.0)
    _, lng = monthly(days, daily(price, fund, pos), lo, hi)
    _, sht = monthly(days, daily(price, fund, neg), lo, hi)
    _, rv = monthly(days, daily(price, fund, wrev), lo, hi)
    sel = (days >= lo) & (days <= hi)
    held = (w[sel] != 0).sum(axis=1)
    turnover = float(np.abs(np.diff(w, axis=0)).sum(axis=1)[sel[1:]].sum() / max(1, sel.sum()) * 365)
    # rho[t] belongs to the book held from t + 2; take the signal days whose books fall in the window
    rsel = np.zeros(len(days), dtype=bool)
    rsel[:-2] = sel[2:]
    return {"before_costs": summarise(m, g), "funding_part_ann": float(f.mean() * 12),
            "price_part_ann": float(p.mean() * 12), "avg_coins_held": float(held.mean()),
            "share_days_invested": float((held > 0).mean()), "turnover_a_year_gross": turnover,
            "coins_ever_held": int((w[sel] != 0).any(axis=0).sum()),
            "long_side": summarise(m, lng), "short_side": summarise(m, sht),
            "rank_corr_funding_vs_7d_return": float(np.nanmean(rho[rsel])),
            "reversal_book": summarise(m, rv), "versus_reversal": versus(net, rv),
            "after_tax_30pct_positive_months": summarise(m, after_tax(net))}  # fmt: skip


def data_check(days: np.ndarray, syms: list[str], pclose: np.ndarray, count: np.ndarray) -> dict[str, Any]:
    ok = eligible(syms, pclose, count)
    sel = (days >= FIT[0]) & (days <= FIT[1])
    n_elig = ok[sel].sum(axis=1)
    share = float((n_elig >= MIN_COINS).mean())
    tsel = (days >= TEST[0]) & (days <= TEST[1])
    return {"fit_days": int(sel.sum()), "share_fit_days_20_eligible": share, "eligible_min": int(n_elig.min()),
            "eligible_median": float(np.median(n_elig)), "first_fit_day_with_20": int(days[sel][np.argmax(
                n_elig >= MIN_COINS)]), "test_eligible_median": float(np.median(ok[tsel].sum(axis=1))),
            "passes": bool(share >= 0.9)}  # fmt: skip


def load() -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    days, syms, pclose, pqvol = c12.perp_panel()
    z = np.load(c12.UM / "funding.npz")
    paid, known, count = c12.funding_arrays(days, syms, z["sym"], z["time"], z["rate"])
    return days, syms, pclose, pqvol, paid, known, count


def run(stage: str) -> None:
    days, syms, pclose, pqvol, paid, known, count = load()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, syms, pclose, count)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    w, rho = books(days, syms, pclose, pqvol, known, count)
    price, fund = legs(pclose, paid)
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for s in SETTINGS:
            m, r = monthly(days, daily(price, fund, w[f"funding_{s}"]), *FIT)
            sm = summarise(m, r)
            d = describe(days, price, fund, w[f"funding_{s}"], w[f"reversal_{s}"], rho, *FIT)
            out["grid"][s] = {**sm, **d, "qualifies": qualifies(sm)}
            print(s, f"{sm['ann_return']:.3f} t {sm['t_nw']:.2f} sh {sm['sharpe']:.2f} {sm['years_up']}/{sm['years']}",
                  f"gross {d['before_costs']['ann_return']:.3f} fund {d['funding_part_ann']:.3f}",
                  f"price {d['price_part_ann']:.3f} rho {d['rank_corr_funding_vs_7d_return']:.2f}",
                  f"rev {d['reversal_book']['ann_return']:.3f} alpha_t {d['versus_reversal']['alpha_t_nw']:.2f}",
                  out["grid"][s]["qualifies"])  # fmt: skip
        ok = [k for k, v in out["grid"].items() if v["qualifies"]]
        out["frozen"] = max(ok, key=lambda k: out["grid"][k]["sharpe"]) if ok else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print("frozen", out["frozen"])
        return
    f = json.loads((OUT / "fit.json").read_text())
    s = f["frozen"]
    if s is None:
        raise SystemExit("nothing qualified on the fit; no test")
    wf = w[f"funding_{s}"]
    m, r = monthly(days, daily(price, fund, wf), *TEST)
    _, r15 = monthly(days, daily(price, fund, wf, scale=1.5), *TEST)
    _, r2 = monthly(days, daily(price, fund, wf, scale=2.0), *TEST)
    half = len(m) // 2
    res = {"idea": "funding", "setting": s, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, 0.05 / CRYPTO_N), "costs_x2": summarise(m, r2),
           "first_half": summarise(m[:half], r[:half]), "second_half": summarise(m[half:], r[half:]),
           **describe(days, price, fund, wf, w[f"reversal_{s}"], rho, *TEST)}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_funding.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(s, f"{res['ann_return']:.3f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f}",
          f"boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
