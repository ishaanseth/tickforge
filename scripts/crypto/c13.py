"""Crypto round C13: round C12's cash-and-carry funding harvest, unchanged, with the fit starting June 2020
(docs/crypto/C13_plan.md). Reuses c12's functions; only the windows, the idea count and the output differ."""

from __future__ import annotations

import json
import sys
from typing import Any

import c1
import c12
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C13"
FIT = (20200601, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 30
GRID = c12.GRID


def data_check(
    days: np.ndarray, syms: list[str], pclose: np.ndarray, sclose: np.ndarray, count: np.ndarray
) -> dict[str, Any]:
    """C12's data check, on this round's fit Sundays."""
    ok = c12.eligible(syms, pclose, sclose)
    btc = syms.index("BTCUSDT")
    cnt30 = pd.Series(count[:, btc]).rolling(c12.LOOK, min_periods=1).sum().to_numpy()
    sun = [t for t in c12.sundays(days) if FIT[0] <= days[t] <= FIT[1]]
    btc_ok = np.array([np.isfinite(pclose[t, btc]) and cnt30[t] > 0 for t in sun])
    n_elig = np.array([int(ok[t].sum()) for t in sun])
    share_btc = float(btc_ok.mean())
    share_coins = float((n_elig >= c12.MIN_COINS).mean())
    return {"fit_sundays": len(sun), "first_fit_sunday": int(days[sun[0]]),
            "share_btc_funding_and_candle": share_btc, "share_15_eligible_with_spot": share_coins,
            "eligible_min": int(n_elig.min()), "eligible_median": float(np.median(n_elig)),
            "passes": bool(share_btc >= 0.9 and share_coins >= 0.9)}  # fmt: skip


def exposure(days: np.ndarray, w: np.ndarray, lo: int, hi: int) -> dict[str, float]:
    """Share of Sundays in [lo, hi] whose book holds a coin, and coins held per day (all days, invested days)."""
    sun = [t for t in c12.sundays(days) if lo <= days[t] <= hi and t + 2 < len(days)]
    inv = np.array([bool((w[t + 2] > 0).any()) for t in sun])
    sel = (days >= lo) & (days <= hi)
    held = (w[sel] > 0).sum(axis=1)
    return {"share_weeks_invested": float(inv.mean()) if len(inv) else 0.0,
            "avg_coins_held_all_days": float(held.mean()) if len(held) else 0.0,
            "avg_coins_held_invested_days": float(held[held > 0].mean()) if (held > 0).any() else 0.0}  # fmt: skip


def parts(days: np.ndarray, basis: np.ndarray, fund: np.ndarray, w: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    """Funding earned and spot-minus-perpetual drift: simple daily sums per month, annualised (mean x 12), gross."""
    sel = (days >= lo) & (days <= hi)
    mon = days[sel] // 100
    m = np.unique(mon)
    f = np.array([(w * fund).sum(axis=1)[sel][mon == x].sum() for x in m])
    b = np.array([(w * basis).sum(axis=1)[sel][mon == x].sum() for x in m])
    yrs = m // 100
    by_year = {int(y): {"funding": float(f[yrs == y].sum()), "basis": float(b[yrs == y].sum())} for y in np.unique(yrs)}
    return {"funding_earned_ann": float(f.mean() * 12), "basis_drift_ann": float(b.mean() * 12), "by_year": by_year}


def report(days: np.ndarray, basis: np.ndarray, fund: np.ndarray, w: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    return {**c12.describe(days, basis, fund, w, lo, hi), **exposure(days, w, lo, hi),
            **parts(days, basis, fund, w, lo, hi)}  # fmt: skip


def run(stage: str) -> None:
    days, syms, pclose, pqvol, sclose, paid, known, count = c12.load()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, syms, pclose, sclose, count)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    w = c12.books(days, syms, pclose, pqvol, sclose, known)
    basis, fund = c12.legs(pclose, sclose, paid)
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for h in GRID:
            name = f"H{int(h * 100)}"
            m, r = monthly(days, c12.daily(basis, fund, w[name]), *FIT)
            s = summarise(m, r)
            out["grid"][name] = {**s, **report(days, basis, fund, w[name], *FIT), "qualifies": qualifies(s)}
            mb, rb = monthly(days, c12.daily(basis, fund, w["btc_" + name]), *FIT)
            out["grid"][name]["bitcoin_only"] = summarise(mb, rb)
            o = out["grid"][name]
            print(name, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} sh {s['sharpe']:.2f} {s['years_up']}/{s['years']}",
                  f"gross {o['before_costs']['ann_return']:.3f} fund {o['funding_earned_ann']:.3f}",
                  f"basis {o['basis_drift_ann']:.3f} coins {o['avg_coins_held_all_days']:.1f}",
                  f"wk_inv {o['share_weeks_invested']:.2f} btc {o['bitcoin_only']['ann_return']:.3f}",
                  o["qualifies"])  # fmt: skip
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
    m, r = monthly(days, c12.daily(basis, fund, w[name]), *TEST)
    _, r15 = monthly(days, c12.daily(basis, fund, w[name], scale=1.5), *TEST)
    res = {"idea": "carry", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, bar), **report(days, basis, fund, w[name], *TEST)}  # fmt: skip
    mb, rb = monthly(days, c12.daily(basis, fund, w["btc_" + name]), *TEST)
    res["bitcoin_only"] = summarise(mb, rb)
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_carry.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(name, f"{res['ann_return']:.3f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f}",
          f"boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
