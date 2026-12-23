"""Crypto round C5: Wikipedia attention spikes on Bitcoin, and an Ether catch-up (docs/crypto/C5_plan.md)."""

from __future__ import annotations

import json
import sys
from typing import Any

import c1
import c3
import numpy as np

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C5"
FITS = {"attention": (20150701, 20201231), "eth_catchup": (20180101, 20201231)}
CRYPTO_N = 15


def attention_weights(spikes: list[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Hold Bitcoin except over days t+2 to t+8 after a spike on day t."""
    d, c = c1.closes("BTC-USD")
    idx = {int(x): i for i, x in enumerate(d)}
    w = np.ones(len(d))
    w[:2] = 0.0
    for s in spikes:
        if s in idx:
            i = idx[s]
            w[i + 2 : i + 9] = 0.0
    return d, c[:, None], w[:, None]


def catchup_weights() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Hold Ether over day t+2 when Bitcoin beat Ether by more than 3% on day t."""
    d, c = c3.panel()
    r = np.zeros_like(c)
    r[1:] = c[1:] / c[:-1] - 1.0
    sig = (r[:, 0] - r[:, 1]) > 0.03
    sig[0] = False
    w = np.zeros_like(c)
    w[2:, 1] = sig[:-2]
    return d, c, w


def weights(idea: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if idea == "attention":
        return attention_weights(json.loads((OUT / "wiki_spikes.json").read_text())["spike_days"])
    return catchup_weights()


def describe(d: np.ndarray, c: np.ndarray, w: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    out = c3.describe(d, c, w, lo, hi)
    out["share_held"] = float(w[(d >= lo) & (d <= hi)].sum(axis=1).mean())
    return out


def fit() -> None:
    out: dict[str, Any] = {}
    for idea, (lo, hi) in FITS.items():
        d, c, w = weights(idea)
        m, r = monthly(d, c3.daily(c, w), lo, hi)
        s = summarise(m, r)
        out[idea] = {**s, **describe(d, c, w, lo, hi), "qualifies": qualifies(s), "fit_years": [lo, hi]}
        o = out[idea]
        print(
            idea,
            f"{s['ann_return']:.3f} t {s['t_nw']:.2f} {s['years_up']}/{s['years']}",
            f"gross {o['before_costs']['ann_return']:.3f} btc {o['bitcoin_buy_and_hold']['ann_return']:.3f}",
            f"held {o['share_held']:.2f}",
            o["qualifies"],
        )
    (OUT / "fit.json").write_text(json.dumps(out, indent=1))


def test() -> None:
    f = json.loads((OUT / "fit.json").read_text())
    bar = 0.05 / CRYPTO_N
    out: dict[str, Any] = {"bar": bar, "crypto_tests": CRYPTO_N}
    for idea in FITS:
        if not f[idea]["qualifies"]:
            continue
        d, c, w = weights(idea)
        m, r = monthly(d, c3.daily(c, w), *c1.TEST)
        _, r15 = monthly(d, c3.daily(c, w, scale=1.5), *c1.TEST)
        out[idea] = {**judge(m, r, r15, bar), **describe(d, c, w, *c1.TEST)}
        series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
        (OUT / f"test_{idea}.json").write_text(json.dumps({**out[idea], "idea": idea, "monthly": series}, indent=1))
        o = out[idea]
        print(idea, f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])
    (OUT / "test.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"fit": fit, "test": test}[sys.argv[1]]()
