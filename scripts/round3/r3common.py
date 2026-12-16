"""Shared pieces of the round-3 strategy search (see docs/round3_plan.md).

Round 3 moves from single Nasdaq days to daily returns since 1926 from Kenneth
French's data library, so that a rule can be tested on thousands of unseen
days instead of thirteen. Everything here is numpy only.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "french"
OUT = ROOT / "results" / "round3"

FILES = {
    "factors": "F-F_Research_Data_Factors_daily_CSV.zip",
    "momentum": "F-F_Momentum_Factor_daily_CSV.zip",
    "industries": "49_Industry_Portfolios_daily_CSV.zip",
}
BASE_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"

FIT = (19260701, 19991231)
TEST_START = 20000101
N_IDEAS = 13  # 3 in round 1, 5 in round 2, 5 here
ALPHA = 0.05 / N_IDEAS
NW_LAGS = 6  # Newey-West lags on monthly returns

# Costs (decimal). Industry baskets: one-way cost per dollar traded and a
# borrow fee on the short side. Index futures for market timing. The momentum
# factor's own turnover is charged as a cost per month of holding it.
INDUSTRY_COST = 0.0010
BORROW_PER_YEAR = 0.0025
INDEX_COST = 0.0002
MOM_HOLD_PER_MONTH = 0.0050
MOM_TRADE_COST = 0.0010
TRADING_DAYS = 252

Point = dict[str, Any]


@dataclass
class Data:
    dates: np.ndarray  # int YYYYMMDD
    mkt_rf: np.ndarray  # daily, decimal
    rf: np.ndarray
    mom: np.ndarray
    ind: np.ndarray  # (days, 49) value-weighted industry returns, NaN when missing
    names: list[str]

    @property
    def month(self) -> np.ndarray:
        out: np.ndarray = self.dates // 100
        return out

    def month_ends(self) -> np.ndarray:
        """Row index of the last trading day of every month."""
        m = self.month
        out: np.ndarray = np.flatnonzero(np.r_[m[1:] != m[:-1], True])
        return out


def _rows(text: str) -> Iterator[tuple[list[str], list[list[str]]]]:
    """Yield (header, rows) for each table of daily rows in a French CSV."""
    header: list[str] | None = None
    rows: list[list[str]] = []
    for rec in csv.reader(io.StringIO(text)):
        cells = [c.strip() for c in rec]
        if cells and len(cells[0]) == 8 and cells[0].isdigit() and header is not None:
            rows.append(cells)
            continue
        if rows and header is not None:
            yield header, rows
            header, rows = None, []
        if len(cells) > 1 and cells[0] == "" and any(cells[1:]):
            header = cells[1:]
    if rows and header is not None:
        yield header, rows


def parse_table(text: str) -> tuple[np.ndarray, list[str], np.ndarray]:
    """First table of daily rows: dates, column names, values as decimals (NaN for -99.99/-999)."""
    header, rows = next(_rows(text))
    dates = np.array([int(r[0]) for r in rows], dtype=np.int64)
    vals = np.array([[float(x) for x in r[1 : 1 + len(header)]] for r in rows], dtype=float)
    vals[vals <= -99.99] = np.nan
    return dates, header, vals / 100.0


def source(key: str, data_dir: Path = DATA) -> Path:
    """The library's zip for `key`, or the CSV inside it saved on its own."""
    z = data_dir / FILES[key]
    if z.exists():
        return z
    stem = FILES[key].removesuffix("_CSV.zip").lower()
    for f in sorted(data_dir.glob("*")):
        if f.name.lower() == stem + ".csv":
            return f
    raise SystemExit(f"missing {FILES[key]} (or the CSV inside it) in {data_dir}: run `make data-french`")


def read_text(key: str, data_dir: Path = DATA) -> str:
    path = source(key, data_dir)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            return z.read(z.namelist()[0]).decode("latin-1")
    return path.read_text(encoding="latin-1")


def md5s(data_dir: Path = DATA) -> dict[str, str]:
    return {source(k, data_dir).name: hashlib.md5(source(k, data_dir).read_bytes()).hexdigest() for k in FILES}  # noqa: S324


def load(data_dir: Path = DATA) -> Data:
    fd, fh, fv = parse_table(read_text("factors", data_dir))
    md, _, mv = parse_table(read_text("momentum", data_dir))
    idd, ih, iv = parse_table(read_text("industries", data_dir))
    common = np.intersect1d(np.intersect1d(fd, md), idd)
    pick = [np.searchsorted(d, common) for d in (fd, md, idd)]
    f = fv[pick[0]]
    return Data(
        dates=common,
        mkt_rf=f[:, fh.index("Mkt-RF")],
        rf=f[:, fh.index("RF")],
        mom=mv[pick[1], 0],
        ind=iv[pick[2]],
        names=ih,
    )


# ---------------------------------------------------------------- the engine


def hold(ret: np.ndarray, rebal: np.ndarray, weights: np.ndarray, cost: float, borrow: float = 0.0) -> np.ndarray:
    """Daily net returns of holding `weights[k]` from the day after `rebal[k]`.

    `ret` is (days, assets). Weights are chosen with data up to the close of
    rebal[k] and earn the returns of the following days until the next
    rebalance. Trading cost `cost` per unit of |change in weight| is charged on
    the first day of each holding period; `borrow` (per year) on short weights.
    Days before the first rebalance are NaN. A missing asset return counts as 0.
    """
    n = ret.shape[0]
    out = np.full(n, np.nan)
    r = np.nan_to_num(ret)
    prev = np.zeros(weights.shape[1])
    for k, d in enumerate(rebal):
        end = rebal[k + 1] + 1 if k + 1 < len(rebal) else n
        w = weights[k]
        if d + 1 >= end:
            prev = w
            continue
        seg = r[d + 1 : end] @ w
        seg -= borrow / TRADING_DAYS * np.abs(np.minimum(w, 0.0)).sum()
        seg[0] -= cost * np.abs(w - prev).sum()
        out[d + 1 : end] = seg
        prev = w
    return out


def compound(ret: np.ndarray, window: int, upto: int) -> np.ndarray:
    """Compound return of each column over rows (upto-window, upto]; NaN if any row is missing."""
    seg = ret[upto - window + 1 : upto + 1]
    if seg.shape[0] < window:
        return np.full(ret.shape[1], np.nan)
    out: np.ndarray = np.prod(1.0 + seg, axis=0) - 1.0
    return out


def long_short(score: np.ndarray, k: int, reverse: bool = False) -> np.ndarray:
    """+1/k on the k highest scores and -1/k on the k lowest (the other way if reverse)."""
    w = np.zeros_like(score)
    ok = np.flatnonzero(np.isfinite(score))
    if len(ok) < 2 * k:
        return w
    order = ok[np.argsort(score[ok], kind="stable")]
    lo, hi = order[:k], order[-k:]
    if reverse:
        lo, hi = hi, lo
    w[hi] = 1.0 / k
    w[lo] = -1.0 / k
    return w


# ---------------------------------------------------------------- statistics


def monthly(dates: np.ndarray, daily: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    """Compound daily returns within [lo, hi] (YYYYMMDD) into months; returns (yyyymm, returns)."""
    sel = (dates >= lo) & (dates <= hi) & np.isfinite(daily)
    d, r = dates[sel] // 100, daily[sel]
    months, idx = np.unique(d, return_index=True)
    out = np.array([np.prod(1.0 + s) - 1.0 for s in np.split(r, idx[1:])]) if len(r) else np.array([])
    return months, out


def newey_west_t(x: np.ndarray, lags: int = NW_LAGS) -> float:
    """t-statistic of the mean of x with a Bartlett-kernel Newey-West variance."""
    n = len(x)
    e = x - x.mean()
    s = float(e @ e) / n
    for j in range(1, lags + 1):
        s += 2.0 * (1.0 - j / (lags + 1)) * float(e[j:] @ e[:-j]) / n
    return float(x.mean() / math.sqrt(s / n)) if s > 0 else 0.0


def max_drawdown(r: np.ndarray) -> float:
    wealth = np.cumprod(1.0 + r)
    peak = np.maximum.accumulate(np.r_[1.0, wealth])[1:]
    return float((wealth / peak - 1.0).min()) if len(r) else 0.0


def summarise(months: np.ndarray, r: np.ndarray) -> dict[str, Any]:
    years = months // 100
    yrs = np.unique(years)
    by_year = np.array([np.prod(1.0 + r[years == y]) - 1.0 for y in yrs])
    t = newey_west_t(r)
    n = len(r)
    return {
        "months": int(n),
        "first": int(months[0]) if n else None,
        "last": int(months[-1]) if n else None,
        "mean_month": float(r.mean()),
        "ann_return": float(r.mean() * 12),
        "ann_vol": float(r.std(ddof=1) * math.sqrt(12)),
        "sharpe": float(r.mean() / r.std(ddof=1) * math.sqrt(12)) if r.std() > 0 else 0.0,
        "t_nw": t,
        "p_one_sided": float(stats.t.sf(t, n - 1)),
        "years": len(yrs),
        "years_up": int((by_year > 0).sum()),
        "max_drawdown": max_drawdown(r),
        "worst_month": float(r.min()),
    }


def excess_over_market(
    months: np.ndarray, s: np.ndarray, m: np.ndarray, beta: float | None = None
) -> tuple[np.ndarray, float]:
    """Strategy minus beta times the market, with beta estimated on the same months unless given."""
    if beta is None:
        c = np.cov(s, m)
        beta = float(c[0, 1] / c[1, 1])
    out: np.ndarray = s - beta * m
    return out, beta


# ---------------------------------------------------------------- fit and test

Evaluate = Callable[[Data, Point], np.ndarray]


def series(
    data: Data, daily: np.ndarray, lo: int, hi: int, vs_market: bool, beta: float | None = None
) -> tuple[np.ndarray, np.ndarray, float | None]:
    months, r = monthly(data.dates, daily, lo, hi)
    if not vs_market:
        return months, r, None
    _, m = monthly(data.dates, np.where(np.isfinite(daily), data.mkt_rf, np.nan), lo, hi)
    x, b = excess_over_market(months, r, m, beta)
    return months, x, b


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def passes(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA)


def save(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n")


def run(name: str, stage: str, grid: list[Point], evaluate: Evaluate, vs_market: bool = False) -> None:
    data = load()
    if stage == "fit":
        rows = []
        for p in grid:
            months, r, b = series(data, evaluate(data, p), *FIT, vs_market)
            s = summarise(months, r)
            rows.append({**p, **s, "beta": b, "qualifies": qualifies(s)})
        ok = [x for x in rows if x["qualifies"]]
        frozen = max(ok, key=lambda x: x["sharpe"]) if ok else None
        save(
            OUT / f"{name}_fit.json",
            {
                "idea": name,
                "fit": list(FIT),
                "grid_points": len(grid),
                "qualifying": len(ok),
                "frozen": frozen,
                "grid": rows,
                "data_last_day": int(data.dates[-1]),
                "sources_md5": md5s(),
            },
        )
        print(name, "qualifying", len(ok), "of", len(grid), "frozen", frozen and {k: frozen[k] for k in grid[0]})
        return
    if stage == "test":
        fz = OUT / "frozen.json"
        if not fz.exists():
            raise SystemExit("no frozen rules: commit results/round3/frozen.json before the test")
        rule = json.loads(fz.read_text()).get(name)
        if rule is None:
            raise SystemExit(f"{name} has no frozen rule")
        p = {k: rule[k] for k in rule["params"]}
        daily = evaluate(data, p)
        hi = int(data.dates[-1])
        months, r, _ = series(data, daily, TEST_START, hi, vs_market, rule.get("beta"))
        s = summarise(months, r)
        save(
            OUT / f"{name}_test.json",
            {
                "idea": name,
                "rule": p,
                "test": [TEST_START, hi],
                **s,
                "bar": ALPHA,
                "passes": passes(s),
                "monthly": [[int(a), float(b)] for a, b in zip(months, r, strict=True)],
            },
        )
        print(name, json.dumps({k: s[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years")}))
        print(name, "passes" if passes(s) else "does not pass")
        return
    raise SystemExit(f"unknown stage {stage}")
