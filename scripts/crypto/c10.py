"""Crypto round C10: short-term reversal and volume shocks across Binance USDT coins (docs/crypto/C10_plan.md)."""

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

OUT = c1.ROOT / "results" / "crypto" / "C10"
FIT = (20181001, 20201231)
IDEAS = ("reversal", "volshock")
CRYPTO_N = 26
SHORT, LONG = 7, 60


def books(days: np.ndarray, syms: list[str], close: np.ndarray, qvol: np.ndarray) -> dict[str, np.ndarray]:
    """C6's universe and book; picks at Sunday's close t, traded at Monday's close, held t+2..t+8."""
    n, k = close.shape
    ex = c6.excluded(syms)
    seen = np.cumsum(np.isfinite(close), axis=0)
    qv = pd.DataFrame(qvol)
    medv = qv.rolling(30, min_periods=20).median().to_numpy()
    hi30 = pd.DataFrame(close).rolling(30, min_periods=20).max().to_numpy()
    lo30 = pd.DataFrame(close).rolling(30, min_periods=20).min().to_numpy()
    recent = qv.rolling(SHORT, min_periods=SHORT).mean().to_numpy()  # days t-6..t
    prior = qv.shift(SHORT).rolling(LONG, min_periods=LONG).median().to_numpy()  # days t-66..t-7
    out = {i: np.zeros((n, k)) for i in IDEAS}
    sundays = [t for t in range(n) if date(days[t] // 10000, days[t] // 100 % 100, days[t] % 100).weekday() == 6]
    for t in sundays:
        if t < SHORT:
            continue
        with np.errstate(invalid="ignore"):
            pegged = (lo30[t] >= 0.98) & (hi30[t] <= 1.02)
        ok = ~ex & ~pegged & (seen[t] >= c6.MIN_DAYS) & np.isfinite(close[t]) & np.isfinite(medv[t])
        cand = np.where(ok)[0]
        if len(cand) < c6.PICK:
            continue
        uni = cand[np.argsort(-medv[t, cand], kind="stable")[: c6.TOP]]
        with np.errstate(invalid="ignore", divide="ignore"):
            ret7 = close[t, uni] / close[t - SHORT, uni] - 1.0
            pv = prior[t, uni]
            shock = np.where(pv > 0, recent[t, uni] / pv, np.nan)
        for idea, score in (("reversal", ret7), ("volshock", -shock)):
            good = np.isfinite(score)
            if good.sum() < c6.PICK:
                continue
            pick = uni[good][np.argsort(score[good], kind="stable")[: c6.PICK]]
            out[idea][t + 2 : t + 9] = 0.0
            out[idea][t + 2 : t + 9, pick] = 1.0 / c6.PICK
    return out


def run(stage: str) -> None:
    c6.FIT = FIT  # c7.data_check reads the fit window from c6
    days, syms, close, qvol = c6.panel()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = c7.data_check(days, syms, close)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    w = books(days, syms, close, qvol)
    btc = syms.index("BTCUSDT")
    if stage == "fit":
        out: dict[str, Any] = {}
        for idea in IDEAS:
            m, r = monthly(days, c6.daily(close, w[idea]), *FIT)
            s = summarise(m, r)
            out[idea] = {**s, **c6.describe(days, close, w[idea], *FIT, btc), "qualifies": qualifies(s)}
            o = out[idea]
            print(idea, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']}",
                  f"gross {o['before_costs']['ann_return']:.3f} btc {o['bitcoin_buy_and_hold']['ann_return']:.3f}",
                  f"turnover {o['turnover_a_year']:.1f}", o["qualifies"])  # fmt: skip
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        return
    f = json.loads((OUT / "fit.json").read_text())
    bar = 0.05 / CRYPTO_N
    res2: dict[str, Any] = {"bar": bar, "crypto_tests": CRYPTO_N}
    for idea in IDEAS:
        if not f[idea]["qualifies"]:
            continue
        m, r = monthly(days, c6.daily(close, w[idea]), *c1.TEST)
        _, r15 = monthly(days, c6.daily(close, w[idea], scale=1.5), *c1.TEST)
        res2[idea] = {**judge(m, r, r15, bar), **c6.describe(days, close, w[idea], *c1.TEST, btc)}
        series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
        (OUT / f"test_{idea}.json").write_text(json.dumps({**res2[idea], "idea": idea, "monthly": series}, indent=1))
        o = res2[idea]
        print(idea, f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])
    (OUT / "test.json").write_text(json.dumps(res2, indent=1))


if __name__ == "__main__":
    run(sys.argv[1])
