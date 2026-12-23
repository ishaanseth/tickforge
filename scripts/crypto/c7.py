"""Crypto round C7: C6's two books with a data check suited to USDT prices (docs/crypto/C7_plan.md)."""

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

OUT = c1.ROOT / "results" / "crypto" / "C7"
CRYPTO_N = 19


def data_check(days: np.ndarray, syms: list[str], close: np.ndarray) -> dict[str, Any]:
    yd, yc = c1.closes("BTC-USD")
    y = pd.Series(yc, index=yd).reindex(days).to_numpy()
    b = close[:, syms.index("BTCUSDT")]
    sel = (days >= c6.FIT[0]) & (days <= c6.FIT[1])
    rb = np.r_[np.nan, b[1:] / b[:-1] - 1.0][sel]
    ry = np.r_[np.nan, y[1:] / y[:-1] - 1.0][sel]
    ok = np.isfinite(rb) & np.isfinite(ry)
    corr = float(np.corrcoef(rb[ok], ry[ok])[0, 1])
    lv = np.abs(b[sel] / y[sel] - 1.0)
    within = float((lv[np.isfinite(lv)] <= 0.03).mean())
    ex = c6.excluded(syms)
    seen = np.cumsum(np.isfinite(close), axis=0)
    counts = []
    for t in np.where(sel)[0]:
        if date(days[t] // 10000, days[t] // 100 % 100, days[t] % 100).weekday() == 6:
            counts.append(int((~ex & (seen[t] >= c6.MIN_DAYS) & np.isfinite(close[t])).sum()))
    share15 = float((np.array(counts) >= 15).mean())
    return {"return_correlation": corr, "share_within_3pct": within, "sundays": len(counts),
            "median_eligible": float(np.median(counts)), "share_sundays_15_plus": share15,
            "passes": bool(corr >= 0.98 and within >= 0.99 and share15 >= 0.9)}  # fmt: skip


def run(stage: str) -> None:
    days, syms, close, qvol = c6.panel()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, syms, close)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    w = c6.books(days, syms, close, qvol)
    btc = syms.index("BTCUSDT")
    if stage == "fit":
        out: dict[str, Any] = {}
        for idea in c6.IDEAS:
            m, r = monthly(days, c6.daily(close, w[idea]), *c6.FIT)
            s = summarise(m, r)
            out[idea] = {**s, **c6.describe(days, close, w[idea], *c6.FIT, btc), "qualifies": qualifies(s)}
            o = out[idea]
            print(idea, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']}",
                  f"gross {o['before_costs']['ann_return']:.3f} btc {o['bitcoin_buy_and_hold']['ann_return']:.3f}",
                  f"turnover {o['turnover_a_year']:.1f}", o["qualifies"])  # fmt: skip
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        return
    f = json.loads((OUT / "fit.json").read_text())
    bar = 0.05 / CRYPTO_N
    res2: dict[str, Any] = {"bar": bar, "crypto_tests": CRYPTO_N}
    for idea in c6.IDEAS:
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
