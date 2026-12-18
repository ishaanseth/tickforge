"""Round 56: dual momentum among Indian ETFs and gold (docs/round56_plan.md), idea 120.

At each month's last trading day, hold the K of four NSE ETFs with the best L-month returns, each only if it beat
cash over those months, from the next day's close. Judged over a cash rate of 6.5% a year.

Usage: python r56.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, monthly, save, summarise
from r5common import DATA5, LAST_DAY5
from r5common import read as read_index

DATA56 = ROOT / "data" / "etf56"
OUT56 = ROOT / "results" / "round56"
N_TESTS56 = 120  # 119 tests in rounds 1 to 55 and the fund test, 1 idea here
ALPHA56 = 0.05 / N_TESTS56
ETFS = ("NIFTYBEES", "JUNIORBEES", "BANKBEES", "GOLDBEES")
INDEX_OF = {"NIFTYBEES": (DATA5, "nifty"), "JUNIORBEES": (ROOT / "data" / "india6", "next50"),
            "BANKBEES": (DATA5, "bank")}  # fmt: skip
CASH = 0.065
LOOKBACKS = (6, 12)
TOPS = (1, 2)
FIT56 = (20080101, 20161231)
TEST56 = (20170101, 20261130)
BIG_MOVE = 0.15
SPLIT_GAP = 0.05
MIN_CLOSE_SHARE = 0.95
DAYS_A_YEAR = 250
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={now}&interval=1d"

# Per rupee traded in ETF units (delivery), December 2026.
STAMP_BUY = 0.00015
STT_ETF_SELL = 0.00001
FEES = (0.0000297 + 10 / 1e7) * 1.18
SLIP56 = 0.001


def side_costs56(scale: float = 1.0) -> tuple[float, float]:
    return scale * (STAMP_BUY + FEES + SLIP56), scale * (STT_ETF_SELL + FEES + SLIP56)


def parse_adj(obj: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    """(YYYYMMDD in the exchange's time zone, adjusted close) from a Yahoo chart response; days without one dropped."""
    res = obj["chart"]["result"][0]
    off = int(res["meta"].get("gmtoffset", 0))
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    dates, cl = [], []
    for t, c in zip(res["timestamp"], adj, strict=True):
        if c is None:
            continue
        d = datetime.fromtimestamp(int(t) + off, tz=timezone.utc)
        dates.append(d.year * 10000 + d.month * 100 + d.day)
        cl.append(float(c))
    dd = np.array(dates, dtype=np.int64)
    _, keep = np.unique(dd, return_index=True)
    return dd[keep], np.array(cl)[keep]


def on_calendar(cal: np.ndarray, d: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Closes on the calendar's days, carried forward over missing days, NaN before the first."""
    out = np.full(len(cal), np.nan)
    k = np.searchsorted(d, cal, side="right") - 1
    ok = k >= 0
    out[ok] = c[k[ok]]
    return out


def day_returns(close: np.ndarray) -> np.ndarray:
    out = np.full(close.shape, np.nan)
    out[1:] = close[1:] / close[:-1] - 1.0
    return out


def fix_splits(
    ret: np.ndarray, idx_ret: np.ndarray | None, dates: np.ndarray
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Moves beyond BIG_MOVE: replaced by the index's where they differ by more than SPLIT_GAP, else kept; with no
    index, set to zero."""
    out, log = ret.copy(), []
    for i in np.flatnonzero(np.isfinite(ret) & (np.abs(ret) > BIG_MOVE)):
        ix = None if idx_ret is None else float(idx_ret[i])
        if ix is None or not np.isfinite(ix):
            out[i] = 0.0
            action = "set to zero"
        elif abs(float(ret[i]) - ix) > SPLIT_GAP:
            out[i] = ix
            action = "replaced by the index"
        else:
            action = "kept"
        log.append({"date": int(dates[i]), "move": float(ret[i]), "index": ix, "action": action})
    return out, log


def month_ends(dates: np.ndarray) -> np.ndarray:
    ym = dates // 100
    out: np.ndarray = np.flatnonzero(np.r_[ym[1:] != ym[:-1], True])
    return out


@dataclass
class Data56:
    dates: np.ndarray
    close: np.ndarray  # (day, etf) adjusted, carried forward
    ret: np.ndarray  # (day, etf) day returns after the split check, NaN before listing
    log: dict[str, list[dict[str, Any]]]
    have: np.ndarray  # (day, etf) Yahoo had a close that day


def choose(close: np.ndarray, t: int, t0: int, k: int, cash: float, months: int) -> np.ndarray:
    """Equal weights on the top k by return from t0 to t that beat cash over the months; zeros elsewhere."""
    past = close[t] / close[t0] - 1.0
    hurdle = (1.0 + cash) ** (months / 12.0) - 1.0
    ok = np.flatnonzero(np.isfinite(past) & (past > hurdle))
    order = ok[np.lexsort((ok, -past[ok]))][:k]
    w = np.zeros(close.shape[1])
    w[order] = 1.0 / k
    return w


def book56(d: Data56, lookback: int, k: int, cash: float = CASH, scale: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Daily return over cash, and the weights held each day (before drift)."""
    buy, sell = side_costs56(scale)
    me = month_ends(d.dates)
    trade_on = {int(me[j]) + 1: choose(d.close, int(me[j]), int(me[j - lookback]), k, cash, lookback)
                for j in range(lookback, len(me)) if int(me[j]) + 1 < len(d.dates)}  # fmt: skip
    daily_cash = (1.0 + cash) ** (1.0 / DAYS_A_YEAR) - 1.0
    n, m = d.ret.shape
    out = np.full(n, np.nan)
    held = np.zeros((n, m))
    w = np.zeros(m)
    started = False
    for i in range(n):
        if started:
            r = np.nan_to_num(d.ret[i])
            gross = float(w @ r)
            out[i] = gross - daily_cash * float(w.sum())
            w = w * (1.0 + r) / (1.0 + gross)
            held[i] = w
        if i in trade_on:
            target = trade_on[i]
            dw = target - w
            cost = buy * float(np.clip(dw, 0, None).sum()) + sell * float(np.clip(-dw, 0, None).sum())
            out[i] = (out[i] if started else 0.0) - cost
            w, started = target, True
    return out, held


def load(data_dir: Path = DATA56) -> Data56:
    cal, _, _ = read_index("nifty")
    closes, rets, haves, log = [], [], [], {}
    for name in ETFS:
        dd, cc = parse_adj(json.loads((data_dir / f"{name}.json").read_text()))
        keep = dd <= LAST_DAY5
        dd, cc = dd[keep], cc[keep]
        close = on_calendar(cal, dd, cc)
        idx_ret = None
        if name in INDEX_OF:
            ddir, iname = INDEX_OF[name]
            idd, _, icl = read_index(iname, ddir)
            idx_ret = day_returns(on_calendar(cal, idd, icl))
        r, log[name] = fix_splits(day_returns(close), idx_ret, cal)
        closes.append(close)
        rets.append(r)
        haves.append(np.isin(cal, dd))
    return Data56(cal, np.column_stack(closes), np.column_stack(rets), log, np.column_stack(haves))


def rebuild_close(d: Data56) -> np.ndarray:
    """Closes rebuilt from the checked returns, so a fixed split day does not distort past returns."""
    out = np.full(d.close.shape, np.nan)
    for j in range(d.close.shape[1]):
        first = np.flatnonzero(np.isfinite(d.close[:, j]))
        if len(first):
            f = int(first[0])
            out[f:, j] = np.cumprod(1.0 + np.nan_to_num(np.r_[0.0, d.ret[f + 1 :, j]]))
    return out


def download(data_dir: Path = DATA56) -> None:
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    md5 = {}
    for name in ETFS:
        req = urllib.request.Request(URL.format(t=name + ".NS", now=now), headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            body = resp.read()
        (data_dir / f"{name}.json").write_bytes(body)
        md5[f"{name}.json"] = hashlib.md5(body).hexdigest()  # noqa: S324
        time.sleep(1)
    OUT56.mkdir(parents=True, exist_ok=True)
    save(OUT56 / "source_md5.json", md5)


def stats(d: Data56, r: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    return summarise(*monthly(d.dates, r, lo, hi))


def main(stage: str) -> None:
    OUT56.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        return
    d = load()
    d.close = rebuild_close(d)
    if stage == "check":
        fit = (d.dates >= FIT56[0]) & (d.dates <= FIT56[1])
        out: dict[str, Any] = {}
        for j, name in enumerate(ETFS):
            listed = fit & np.isfinite(d.close[:, j])
            first = int(d.dates[np.flatnonzero(np.isfinite(d.close[:, j]))[0]])
            cs = float(d.have[listed, j].mean()) if listed.any() else 0.0
            out[name] = {"first_day": first, "close_share_in_fit": cs, "ok": cs >= MIN_CLOSE_SHARE,
                         "big_moves": d.log[name]}  # fmt: skip
        out["passes_plan_check"] = all(out[n]["ok"] for n in ETFS)
        save(OUT56 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT56 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for lb, k in product(LOOKBACKS, TOPS):
            r, held = book56(d, lb, k, scale=scale)
            s = stats(d, r, *FIT56)
            ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            fit = (d.dates >= FIT56[0]) & (d.dates <= FIT56[1])
            share = held[fit].sum(axis=0) / max(int(fit.sum()), 1)
            rows.append({"lookback": lb, "top": k, **s, "qualifies": ok,
                         "held_share": dict(zip(ETFS, share.tolist(), strict=True))})  # fmt: skip
        if stage == "gross":  # the fit years with no costs, a description only
            save(OUT56 / "gross.json", [{"lookback": w["lookback"], "top": w["top"],
                                         "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                        for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen = None if best is None else {k: best[k] for k in ("lookback", "top", "sharpe", "t_nw", "ann_return")}
            save(OUT56 / "fit.json", {"grid": rows})
            save(OUT56 / "frozen.json", {"dual_momentum": frozen})
            print("frozen", frozen)
        for w in rows:
            print(w["lookback"], w["top"], round(w["ann_return"], 4), round(w["sharpe"], 2), round(w["t_nw"], 2),
                  w["years_up"], w["years"])  # fmt: skip
    elif stage == "test":
        rule = json.loads((OUT56 / "frozen.json").read_text())["dual_momentum"]
        if rule is None:
            raise SystemExit("nothing frozen")
        lb, k = int(rule["lookback"]), int(rule["top"])
        r, held = book56(d, lb, k)
        s = stats(d, r, *TEST56)
        checks: dict[str, Any] = {"double_costs": {q: stats(d, book56(d, lb, k, scale=2.0)[0], *TEST56)[q]
                                                   for q in KEEP}}  # fmt: skip
        for tag, lo, hi in (("2017_2021", 20170101, 20211231), ("2022_on", 20220101, TEST56[1])):
            checks[tag] = {q: stats(d, r, lo, hi)[q] for q in KEEP}
        for rate in (0.05, 0.08):
            checks[f"cash_{int(rate * 100)}pct"] = {q: stats(d, book56(d, lb, k, cash=rate)[0], *TEST56)[q]
                                                    for q in KEEP}  # fmt: skip
        daily_cash = (1.0 + CASH) ** (1.0 / DAYS_A_YEAR) - 1.0
        nifty = np.nan_to_num(d.ret[:, 0]) - daily_cash
        checks["over_nifty_etf"] = {q: stats(d, r - nifty, *TEST56)[q] for q in KEEP}
        test = (d.dates >= TEST56[0]) & (d.dates <= TEST56[1])
        hs: np.ndarray = held[test].sum(axis=0) / max(int(test.sum()), 1)
        checks["held_share"] = {**dict(zip(ETFS, hs.tolist(), strict=True)), "cash": float(1.0 - hs.sum())}
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA56)
        months, x = monthly(d.dates, r, *TEST56)
        res = {"rule": rule, **s, "bar": ALPHA56, "passes": passes, "checks": checks,
               "monthly": [[int(a), float(b)] for a, b in zip(months, x, strict=True)]}  # fmt: skip
        save(OUT56 / "test.json", res)
        print({q: res[q] for q in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
