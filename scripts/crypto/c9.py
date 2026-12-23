"""Crypto round C9: buying new USDT listings on Binance (docs/crypto/C9_plan.md)."""

from __future__ import annotations

import json
import sys
from typing import Any

import c1
import c6
import numpy as np

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C9"
FIT = (20180101, 20201231)
HOLDS = {"hold7": 7, "hold30": 30}
CRYPTO_N = 23


def listings(days: np.ndarray, syms: list[str], close: np.ndarray) -> list[tuple[int, int]]:
    """(first-candle row, column) per eligible pair; pairs trading on the panel's first day are left out."""
    ex = c6.excluded(syms)
    out = []
    for j in range(close.shape[1]):
        if ex[j]:
            continue
        rows = np.where(np.isfinite(close[:, j]))[0]
        if len(rows) and rows[0] > 0:
            out.append((int(rows[0]), j))
    return out


def weights(days: np.ndarray, syms: list[str], close: np.ndarray, hold: int) -> np.ndarray:
    """Bought at the close of t+1, so held over days t+2 .. t+1+hold; equal weight among coins held."""
    n, k = close.shape
    held = np.zeros((n, k), dtype=bool)
    for t, j in listings(days, syms, close):
        held[t + 2 : t + 2 + hold, j] = True
    cnt = held.sum(axis=1, keepdims=True)
    return np.where(cnt > 0, held / np.maximum(cnt, 1), 0.0)


def run(stage: str) -> None:
    days, syms, close, _ = c6.panel()
    OUT.mkdir(parents=True, exist_ok=True)
    lst = listings(days, syms, close)
    if stage == "check":
        n_fit = sum(FIT[0] <= days[t] <= FIT[1] for t, _ in lst)
        res: dict[str, Any] = {"listings_fit": int(n_fit), "listings_all": len(lst), "passes": bool(n_fit >= 40)}
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    btc = syms.index("BTCUSDT")
    if stage == "fit":
        out: dict[str, Any] = {}
        for idea, h in HOLDS.items():
            w = weights(days, syms, close, h)
            m, r = monthly(days, c6.daily(close, w), *FIT)
            s = summarise(m, r)
            invested = float(w[(days >= FIT[0]) & (days <= FIT[1])].sum(axis=1).mean())
            out[idea] = {**s, **c6.describe(days, close, w, *FIT, btc), "qualifies": qualifies(s),
                         "share_days_invested": invested}  # fmt: skip
            o = out[idea]
            print(idea, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']}",
                  f"gross {o['before_costs']['ann_return']:.3f} btc {o['bitcoin_buy_and_hold']['ann_return']:.3f}",
                  f"invested {o['share_days_invested']:.2f}", o["qualifies"])  # fmt: skip
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        return
    f = json.loads((OUT / "fit.json").read_text())
    bar = 0.05 / CRYPTO_N
    res2: dict[str, Any] = {"bar": bar, "crypto_tests": CRYPTO_N}
    for idea, h in HOLDS.items():
        if not f[idea]["qualifies"]:
            continue
        w = weights(days, syms, close, h)
        m, r = monthly(days, c6.daily(close, w), *c1.TEST)
        _, r15 = monthly(days, c6.daily(close, w, scale=1.5), *c1.TEST)
        res2[idea] = {**judge(m, r, r15, bar), **c6.describe(days, close, w, *c1.TEST, btc)}
        series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
        (OUT / f"test_{idea}.json").write_text(json.dumps({**res2[idea], "idea": idea, "monthly": series}, indent=1))
        o = res2[idea]
        print(idea, f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])
    (OUT / "test.json").write_text(json.dumps(res2, indent=1))


if __name__ == "__main__":
    run(sys.argv[1])
