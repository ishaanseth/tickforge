"""Crypto round C6: momentum and low volatility across Binance USDT coins, delisted pairs included
(docs/crypto/C6_plan.md)."""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any

import c1
import c3
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C6"
PANEL = c1.ROOT / "data" / "crypto" / "binance" / "daily.npz"
FIT = (20180101, 20201231)
IDEAS = ("momentum", "lowvol")
CRYPTO_N = 17
TOP, PICK, MIN_DAYS = 30, 5, 90
STABLE = {"USDC", "BUSD", "TUSD", "USDP", "PAX", "DAI", "FDUSD", "UST", "USDS", "USDSB", "SUSD", "EUR", "GBP", "AUD",
          "TRY", "BRL", "RUB", "UAH", "NGN", "BIDR", "IDRT", "BVND", "ZAR", "AEUR", "EURI", "XUSD", "USD1", "BKRW",
          "PAXG"}  # fmt: skip
LEVER = ("UP", "DOWN", "BULL", "BEAR")


def panel() -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray]:
    z = np.load(PANEL)
    df = pd.DataFrame({"day": z["day"], "sym": z["sym"], "close": z["close"], "qvol": z["qvol"]})
    df = df.drop_duplicates(["day", "sym"])
    close = df.pivot(index="day", columns="sym", values="close")
    qvol = df.pivot(index="day", columns="sym", values="qvol")
    days = pd.to_datetime(close.index.astype(str))
    full = pd.date_range(days.min(), days.max(), freq="D")
    idx = np.array([int(x.strftime("%Y%m%d")) for x in full])
    close = close.reindex(idx)
    qvol = qvol.reindex(idx)
    return idx, list(close.columns), close.to_numpy(dtype=np.float64), qvol.to_numpy(dtype=np.float64)


def excluded(syms: list[str]) -> np.ndarray:
    bases = {s[:-4] for s in syms}
    out = []
    for s in syms:
        b = s[:-4]
        lever = any(b.endswith(x) and b[: -len(x)] in bases for x in LEVER)  # BTCUP, ETHDOWN, ... (not JUP)
        out.append(b in STABLE or lever)
    return np.array(out)


def books(days: np.ndarray, syms: list[str], close: np.ndarray, qvol: np.ndarray) -> dict[str, np.ndarray]:
    """Weights held over each day for each idea: picks at Sunday's close t, traded at Monday's close, held t+2..t+8."""
    n, k = close.shape
    ex = excluded(syms)
    seen = np.cumsum(np.isfinite(close), axis=0)
    r = np.full_like(close, np.nan)
    r[1:] = close[1:] / close[:-1] - 1.0
    medv = pd.DataFrame(qvol).rolling(30, min_periods=20).median().to_numpy()
    vol30 = pd.DataFrame(r).rolling(30, min_periods=25).std().to_numpy()
    hi30 = pd.DataFrame(close).rolling(30, min_periods=20).max().to_numpy()
    lo30 = pd.DataFrame(close).rolling(30, min_periods=20).min().to_numpy()
    out = {i: np.zeros((n, k)) for i in IDEAS}
    sundays = [t for t in range(n) if date(days[t] // 10000, days[t] // 100 % 100, days[t] % 100).weekday() == 6]
    for t in sundays:
        if t < 21:
            continue
        with np.errstate(invalid="ignore"):
            pegged = (lo30[t] >= 0.98) & (hi30[t] <= 1.02)
        ok = ~ex & ~pegged & (seen[t] >= MIN_DAYS) & np.isfinite(close[t]) & np.isfinite(medv[t])
        cand = np.where(ok)[0]
        if len(cand) < PICK:
            continue
        uni = cand[np.argsort(-medv[t, cand], kind="stable")[:TOP]]
        mom = close[t, uni] / close[t - 21, uni] - 1.0
        lv = vol30[t, uni]
        for idea, score in (("momentum", -mom), ("lowvol", lv)):
            good = np.isfinite(score)
            if good.sum() < PICK:
                continue
            pick = uni[good][np.argsort(score[good], kind="stable")[:PICK]]
            out[idea][t + 2 : t + 9] = 0.0
            out[idea][t + 2 : t + 9, pick] = 1.0 / PICK
    return out


def daily(close: np.ndarray, w: np.ndarray, scale: float = 1.0, gross: bool = False) -> np.ndarray:
    r = np.zeros_like(close)
    with np.errstate(invalid="ignore", divide="ignore"):
        r[1:] = close[1:] / close[:-1] - 1.0
    r = np.nan_to_num(r, nan=0.0, posinf=0.0, neginf=0.0)  # a coin that stops trading keeps its last close
    out = (w * r).sum(axis=1)
    if not gross:
        change = np.abs(np.diff(np.vstack([np.zeros((1, w.shape[1])), w]), axis=0)).sum(axis=1)
        cost = np.zeros(len(close))
        cost[:-1] = change[1:] * c1.SIDE * scale
        out = out - cost
    return np.asarray(out, dtype=np.float64)


def data_check(days: np.ndarray, syms: list[str], close: np.ndarray) -> dict[str, Any]:
    yd, yc = c1.closes("BTC-USD")
    b = close[:, syms.index("BTCUSDT")]
    m = dict(zip(yd.tolist(), yc.tolist(), strict=True))
    sel = [(i, m[int(d)]) for i, d in enumerate(days) if FIT[0] <= d <= FIT[1] and int(d) in m and np.isfinite(b[i])]
    rel = np.array([abs(b[i] / y - 1.0) for i, y in sel])
    share = float((rel <= 0.01).mean())
    return {"days": len(sel), "share_within_1pct": share, "passes": bool(share >= 0.99)}


def describe(days: np.ndarray, close: np.ndarray, w: np.ndarray, lo: int, hi: int, btc: int) -> dict[str, Any]:
    m, g = monthly(days, daily(close, w, gross=True), lo, hi)
    bw = np.zeros_like(w)
    bw[:, btc] = 1.0
    _, bh = monthly(days, daily(close, bw, gross=True), lo, hi)
    used = np.where(w.any(axis=0))[0]
    filled = pd.DataFrame(close[:, used]).ffill().fillna(1.0).to_numpy()
    turnover = float(np.abs(np.diff(w, axis=0)).sum(axis=1)[(days[1:] >= lo) & (days[1:] <= hi)].sum()
                     / max(1, ((days >= lo) & (days <= hi)).sum()) * 365)  # fmt: skip
    return {"before_costs": summarise(m, g), "bitcoin_buy_and_hold": summarise(m, bh), "turnover_a_year": turnover,
            "coins_ever_held": len(used),
            "after_tax_tds_recovered": summarise(m, c3.after_tax(days, filled, w[:, used], lo, hi, True)),
            "after_tax_tds_lost": summarise(m, c3.after_tax(days, filled, w[:, used], lo, hi, False))}  # fmt: skip


def run(stage: str) -> None:
    days, syms, close, qvol = panel()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, syms, close)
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
            m, r = monthly(days, daily(close, w[idea]), *FIT)
            s = summarise(m, r)
            out[idea] = {**s, **describe(days, close, w[idea], *FIT, btc), "qualifies": qualifies(s)}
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
        m, r = monthly(days, daily(close, w[idea]), *c1.TEST)
        _, r15 = monthly(days, daily(close, w[idea], scale=1.5), *c1.TEST)
        res2[idea] = {**judge(m, r, r15, bar), **describe(days, close, w[idea], *c1.TEST, btc)}
        series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
        (OUT / f"test_{idea}.json").write_text(json.dumps({**res2[idea], "idea": idea, "monthly": series}, indent=1))
        o = res2[idea]
        print(idea, f"{o['ann_return']:.3f} t {o['t_nw']:.2f} p {o['p_one_sided']:.4f}", o["checks"], o["passes"])
    (OUT / "test.json").write_text(json.dumps(res2, indent=1))


if __name__ == "__main__":
    run(sys.argv[1])
