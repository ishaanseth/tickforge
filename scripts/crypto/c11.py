"""Crypto round C11: "altcoin season" rotation between Bitcoin and the top-10 altcoin basket
(docs/crypto/C11_plan.md)."""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any

import c1
import c6
import c7
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C11"
FIT = (20181001, 20201231)
LOOKBACKS = (30, 60)
BASKET = 10
CRYPTO_N = 26


def sundays(days: np.ndarray) -> list[int]:
    return [t for t in range(len(days)) if date(days[t] // 10000, days[t] // 100 % 100, days[t] % 100).weekday() == 6]


def baskets(days: np.ndarray, syms: list[str], close: np.ndarray, qvol: np.ndarray) -> dict[int, np.ndarray]:
    """Sunday row -> columns of the alt basket (the 10 largest 30-day median volumes, BTC left out), from data to t."""
    ex = c6.excluded(syms)
    btc = syms.index("BTCUSDT")
    seen = np.cumsum(np.isfinite(close), axis=0)
    medv = pd.DataFrame(qvol).rolling(30, min_periods=20).median().to_numpy()
    hi30 = pd.DataFrame(close).rolling(30, min_periods=20).max().to_numpy()
    lo30 = pd.DataFrame(close).rolling(30, min_periods=20).min().to_numpy()
    out = {}
    for t in sundays(days):
        with np.errstate(invalid="ignore"):
            pegged = (lo30[t] >= 0.98) & (hi30[t] <= 1.02)
        ok = ~ex & ~pegged & (seen[t] >= c6.MIN_DAYS) & np.isfinite(close[t]) & np.isfinite(medv[t])
        ok[btc] = False
        cand = np.where(ok)[0]
        out[t] = cand[np.argsort(-medv[t, cand], kind="stable")[:BASKET]]
    return out


def weights(
    days: np.ndarray, syms: list[str], close: np.ndarray, bk: dict[int, np.ndarray], lookback: int | None
) -> np.ndarray:
    """Weights held over each day: signal at Sunday's close t, traded at Monday's close, held t+2..t+8.
    lookback None = always hold the basket (a description, not judged)."""
    n, k = close.shape
    btc = syms.index("BTCUSDT")
    w = np.zeros((n, k))
    for t, cols in bk.items():
        if t + 2 >= n:
            continue
        hold_alts = False
        if len(cols) >= BASKET:
            if lookback is None:
                hold_alts = True
            elif t >= lookback and np.isfinite(close[t - lookback, btc]):
                past = close[t, cols] / close[t - lookback, cols] - 1.0
                past = past[np.isfinite(past)]
                b = close[t, btc] / close[t - lookback, btc] - 1.0
                hold_alts = bool(len(past) and past.mean() > b)
        w[t + 2 : t + 9] = 0.0
        if hold_alts:
            w[t + 2 : t + 9, cols] = 1.0 / len(cols)
        else:
            w[t + 2 : t + 9, btc] = 1.0
    return w


def data_check(days: np.ndarray, syms: list[str], close: np.ndarray, qvol: np.ndarray) -> dict[str, Any]:
    c6.FIT = FIT  # c7's check reads the fit window from c6
    base = c7.data_check(days, syms, close)
    bk = baskets(days, syms, close, qvol)
    fit_sun = [t for t in bk if FIT[0] <= days[t] <= FIT[1]]
    counts = np.array([len(bk[t]) for t in fit_sun])
    share10 = float((counts >= BASKET).mean())
    return {**base, "share_sundays_10_alts": share10, "c7_passes": base["passes"],
            "passes": bool(base["passes"] and share10 >= 0.9)}  # fmt: skip


def run(stage: str) -> None:
    days, syms, close, qvol = c6.panel()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, syms, close, qvol)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    btc = syms.index("BTCUSDT")
    bk = baskets(days, syms, close, qvol)
    always = weights(days, syms, close, bk, None)
    if stage == "fit":
        out: dict[str, Any] = {}
        for lb in LOOKBACKS:
            w = weights(days, syms, close, bk, lb)
            m, r = monthly(days, c6.daily(close, w), *FIT)
            s = summarise(m, r)
            sel = (days >= FIT[0]) & (days <= FIT[1])
            alt_share = float((w[sel, btc] == 0).mean())
            out[f"lookback{lb}"] = {"lookback": lb, **s, **c6.describe(days, close, w, *FIT, btc),
                                    "share_days_in_alts": alt_share, "qualifies": qualifies(s)}  # fmt: skip
            o = out[f"lookback{lb}"]
            print(lb, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']} sh {s['sharpe']:.2f}",
                  f"gross {o['before_costs']['ann_return']:.3f} btc {o['bitcoin_buy_and_hold']['ann_return']:.3f}",
                  f"alts {alt_share:.2f}", o["qualifies"])  # fmt: skip
        ma, ra = monthly(days, c6.daily(close, always), *FIT)
        out["always_basket"] = {**summarise(ma, ra), **c6.describe(days, close, always, *FIT, btc)}
        print("always basket", f"{out['always_basket']['ann_return']:.3f}")
        ok = [k for k in out if k != "always_basket" and out[k]["qualifies"]]
        out["frozen"] = max(ok, key=lambda k: out[k]["sharpe"]) if ok else None
        print("frozen", out["frozen"])
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        return
    f = json.loads((OUT / "fit.json").read_text())
    res2: dict[str, Any] = {"bar": 0.05 / CRYPTO_N, "crypto_tests": CRYPTO_N, "frozen": f["frozen"]}
    if f["frozen"] is None:
        print("nothing qualified; no test")
        return
    w = weights(days, syms, close, bk, f[f["frozen"]]["lookback"])
    m, r = monthly(days, c6.daily(close, w), *c1.TEST)
    _, r15 = monthly(days, c6.daily(close, w, scale=1.5), *c1.TEST)
    res2["altseason"] = {**judge(m, r, r15, res2["bar"]), **c6.describe(days, close, w, *c1.TEST, btc)}
    ma, ra = monthly(days, c6.daily(close, always), *c1.TEST)
    res2["always_basket"] = {**summarise(ma, ra), **c6.describe(days, close, always, *c1.TEST, btc)}
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    o = res2["altseason"]
    (OUT / "test_altseason.json").write_text(json.dumps({**o, "idea": "altseason", "monthly": series}, indent=1))
    print(f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])
    (OUT / "test.json").write_text(json.dumps(res2, indent=1))


if __name__ == "__main__":
    run(sys.argv[1])
