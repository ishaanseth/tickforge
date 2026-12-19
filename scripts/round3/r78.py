"""Round 78: weekly reversal in stock futures (docs/round78_plan.md), ideas 154 and 155.

Every L trading days, buy the N stock futures with the lowest return over the last L days and sell the N highest
(155: returns less beta times the Nifty future's), held from the next close for L days (METHOD rule 1).

Usage: python r78.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from itertools import product
from typing import Any

import longfo
import numpy as np
from pit import judge
from r3common import ROOT, save, summarise
from r10 import MAX_FUT_MOVE, Ctx10, price, side_cost10

OUT78 = ROOT / "results" / "round78"
N_TESTS78 = 155  # 153 tests to round 77, 2 ideas here
ALPHA78 = 0.05 / N_TESTS78
IDEAS = ("reversal", "residual")
GRID = [{"lookback": lb, "n": n} for lb, n in product((5, 10), (10, 20))]
FIT78 = {"reversal": (201002, 202012), "residual": (201102, 202012)}
TEST78 = (202101, 202611)
BETA_DAYS = 250
BETA_MIN = 120
MIN_DAYS = 0.90
MAX_SKIP = 0.10


@dataclass
class Panel:
    days: np.ndarray
    syms: list[str]
    ret: np.ndarray  # days x syms: near future's return from the previous close, NaN if missing
    mkt: np.ndarray  # Nifty future's excess return each day
    roll: np.ndarray  # day is a monthly expiry, so held positions roll at its close


def _row(fut: np.ndarray | None, expiry: float) -> np.ndarray | None:
    if fut is None:
        return None
    m = fut[fut[:, 0] == expiry]
    return m[0] if len(m) else None


def panel(c: Ctx10) -> Panel:
    syms = sorted({s for day in c.fut for s in day})
    col = {s: k for k, s in enumerate(syms)}
    ret = np.full((len(c.days), len(syms)), np.nan)
    for i in range(1, len(c.days)):
        prev, now = c.fut[i - 1], c.fut[i]
        for sym, rows in prev.items():
            live = rows[rows[:, 0] > c.days[i - 1]]
            if not len(live):
                continue
            e = live[0, 0]
            a, b = price(_row(rows, e)), price(_row(now.get(sym), e))
            if math.isfinite(a) and math.isfinite(b):
                r = b / a - 1.0
                if abs(r) <= MAX_FUT_MOVE:
                    ret[i, col[sym]] = r
    roll = np.zeros(len(c.days), dtype=bool)
    roll[c.expiries] = True
    return Panel(c.days, syms, ret, np.nan_to_num(c.mkt), roll)


def betas(p: Panel) -> np.ndarray:
    """Each day's beta of each stock to the market over the previous BETA_DAYS days (NaN with under BETA_MIN)."""
    f = np.isfinite(p.ret)
    x = np.where(f, p.ret, 0.0)
    m = p.mkt[:, None]

    def win(a: np.ndarray) -> np.ndarray:
        cs = np.vstack([np.zeros((1, a.shape[1])), np.cumsum(a, axis=0)])
        out = np.full(a.shape, np.nan)
        for t in range(len(a)):  # window of days t-BETA_DAYS .. t-1
            lo = max(0, t - BETA_DAYS)
            out[t] = cs[t] - cs[lo]
        return out

    n = win(f.astype(float))
    srm, sr, sm, smm = win(x * m), win(x), win(f * m), win(f * m * m)
    with np.errstate(invalid="ignore", divide="ignore"):
        b: np.ndarray = (srm - sr * sm / n) / (smm - sm * sm / n)
    b[~(n >= BETA_MIN)] = np.nan
    return b


def scores(p: Panel, idea: str, lookback: int, beta: np.ndarray | None = None) -> np.ndarray:
    """Return over the last `lookback` days through day t (NaN unless every day has one)."""
    r = p.ret
    if idea == "residual":
        assert beta is not None
        r = r - beta * p.mkt[:, None]
    out = np.full(r.shape, np.nan)
    for t in range(lookback, len(r)):
        out[t] = r[t - lookback + 1 : t + 1].sum(axis=0)  # NaN if any day is missing
    return out


def positions(sc: np.ndarray, lookback: int, n: int, start: int = 0) -> np.ndarray:
    """Weights held from each day's close: a reading on day t (every `lookback` days) sets +1/n on the n lowest
    scores and -1/n on the n highest from the close of t+1 for `lookback` days; flat with fewer than 2n scores."""
    pos = np.zeros(sc.shape)
    cur = np.zeros(sc.shape[1])
    for j in range(1, len(sc)):
        t = j - 1
        if t >= start and (t - start) % lookback == 0:
            s = sc[t]
            ok = np.flatnonzero(np.isfinite(s))
            cur = np.zeros(sc.shape[1])
            if len(ok) >= 2 * n:
                order = ok[np.argsort(s[ok], kind="stable")]
                cur[order[:n]] = 1.0 / n
                cur[order[-n:]] = -1.0 / n
        pos[j] = cur
    return pos


def daily_net(p: Panel, pos: np.ndarray, scale: float = 1.0) -> np.ndarray:
    c = side_cost10(scale) / 2  # one side, per rupee
    prev = np.vstack([np.zeros((1, pos.shape[1])), pos[:-1]])
    gross = (prev * np.nan_to_num(p.ret)).sum(axis=1)
    trade = np.abs(pos - prev).sum(axis=1)
    rolled = np.abs(prev).sum(axis=1) + np.abs(pos).sum(axis=1)
    out: np.ndarray = gross - c * np.where(p.roll, rolled, trade)
    return out


def monthly(days: np.ndarray, x: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    mo = days // 100
    ms = [m for m in np.unique(mo).tolist() if lo <= m <= hi]
    return np.array(ms, dtype=np.int64), np.array([x[mo == m].sum() for m in ms])


def skipped(days: np.ndarray, pos: np.ndarray, lo: int, hi: int) -> float:
    mo = days // 100
    flat = np.abs(pos).sum(axis=1) == 0
    ms = [m for m in np.unique(mo).tolist() if lo <= m <= hi]
    return sum(int(flat[mo == m].mean() > 0.5) for m in ms) / max(len(ms), 1)


@dataclass
class Book:
    months: np.ndarray
    beyond: np.ndarray
    raw: np.ndarray
    beta: float
    skip: float
    long_side: np.ndarray
    short_side: np.ndarray


def run(p: Panel, sc: np.ndarray, cfg: dict[str, Any], lo: int, hi: int, fit: tuple[int, int], scale: float = 1.0,
        beta: float | None = None) -> Book:  # fmt: skip
    pos = positions(sc, int(cfg["lookback"]), int(cfg["n"]))
    net = daily_net(p, pos, scale)
    if beta is None:
        _, fx = monthly(p.days, daily_net(p, pos, 1.0), *fit)
        _, fmk = monthly(p.days, p.mkt, *fit)
        beta = float(np.polyfit(fmk, fx, 1)[0])
    m, x = monthly(p.days, net, lo, hi)
    _, mk = monthly(p.days, p.mkt, lo, hi)
    prev = np.vstack([np.zeros((1, pos.shape[1])), pos[:-1]])
    r = np.nan_to_num(p.ret)
    _, lng = monthly(p.days, (np.clip(prev, 0, None) * r).sum(axis=1) - p.mkt, lo, hi)
    _, sht = monthly(p.days, p.mkt + (np.clip(prev, None, 0) * r).sum(axis=1), lo, hi)
    return Book(m, x - beta * mk, x, beta, skipped(p.days, pos, lo, hi), lng, sht)


def pairs(months: np.ndarray, x: np.ndarray) -> list[list[float]]:
    return [[int(a), float(b)] for a, b in zip(months, x, strict=True)]


def main(stage: str) -> None:
    OUT78.mkdir(parents=True, exist_ok=True)
    p = panel(longfo.load_long())
    beta = betas(p)
    sc = {(idea, lb): scores(p, idea, lb, beta) for idea in IDEAS for lb in (5, 10)}
    if stage == "check":
        out: dict[str, Any] = {}
        mo = p.days // 100
        for idea in IDEAS:
            k = (mo >= FIT78[idea][0]) & (mo <= FIT78[idea][1])
            cnt = np.isfinite(sc[(idea, 10)][k]).sum(axis=1)
            share = float((cnt >= 40).mean())
            out[idea] = {"fit_days": int(k.sum()), "median_scored": float(np.median(cnt)), "share_with_40": share,
                         "ok": share >= MIN_DAYS}  # fmt: skip
        out["passes_plan_check"] = all(v["ok"] for v in out.values() if isinstance(v, dict))
        save(OUT78 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT78 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        fit_out: dict[str, Any] = {}
        frozen: dict[str, Any] = {}
        for idea in IDEAS:
            fw = FIT78[idea]
            rows = []
            for cfg in GRID:
                b = run(p, sc[(idea, cfg["lookback"])], cfg, *fw, fit=fw, scale=scale)
                s = summarise(b.months, b.beyond)
                ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and b.skip <= MAX_SKIP)
                rows.append({**cfg, **s, "beta": b.beta, "skipped": b.skip, "qualifies": ok,
                             "monthly": pairs(b.months, b.beyond)})  # fmt: skip
                print(idea, cfg, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                      round(b.skip, 3), round(b.beta, 3))  # fmt: skip
            fit_out[idea] = rows
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen[idea] = None if best is None else {k: best[k] for k in ("lookback", "n", "beta", "sharpe", "t_nw",
                                                                           "ann_return")}  # fmt: skip
        if stage == "gross":
            save(OUT78 / "gross.json", {i: [{"lookback": w["lookback"], "n": w["n"],
                                             "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                            for w in rows] for i, rows in fit_out.items()})  # fmt: skip
        else:
            save(OUT78 / "fit.json", fit_out)
            save(OUT78 / "frozen.json", frozen)
            print("frozen", json.dumps(frozen))
    elif stage == "test":
        frozen = json.loads((OUT78 / "frozen.json").read_text())
        res: dict[str, Any] = {}
        for idea, rule in frozen.items():
            if rule is None:
                res[idea] = None
                continue
            cfg = {"lookback": int(rule["lookback"]), "n": int(rule["n"])}
            s_ = sc[(idea, cfg["lookback"])]
            b = run(p, s_, cfg, *TEST78, fit=FIT78[idea], beta=rule["beta"])
            b15 = run(p, s_, cfg, *TEST78, fit=FIT78[idea], scale=1.5, beta=rule["beta"])
            v = judge(b.months, b.beyond, b15.beyond, ALPHA78)
            split: dict[str, Any] = {}
            for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
                x = run(p, s_, cfg, lo, hi, fit=FIT78[idea], beta=rule["beta"])
                split[tag] = summarise(x.months, x.beyond)["ann_return"]
            split["long_side_vs_market"] = summarise(b.months, b.long_side)["ann_return"]
            split["short_side_vs_market"] = summarise(b.months, b.short_side)["ann_return"]
            res[idea] = {"rule": rule, **v, "split": split, "monthly": pairs(b.months, b.beyond)}
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years",
                                           "passes")}, split)  # fmt: skip
        save(OUT78 / "test.json", res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
