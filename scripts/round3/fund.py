"""State-gated momentum (round 4, idea 17) on real fund prices: long IMTM, short EFA.

See docs/fund_test_plan.md, committed before any fund prices were downloaded.

    python scripts/round3/fund.py download   # Yahoo Finance chart data -> data/funds/
    python scripts/round3/fund.py            # run the frozen rule once -> results/fund/
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, save, summarise
from r4common import OUT4, hold4, vol_scale

FUNDS = ["IMTM", "EFA"]
DATA_F = ROOT / "data" / "funds"
OUT_F = ROOT / "results" / "fund"
FIG = ROOT / "docs" / "figures" / "fund_test.png"
CHART_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={now}&interval=1d&events=div%2Csplit"
)

G = 36  # months of market rise required (frozen)
N = 63  # days for the volatility estimate (frozen)
TRADE_COST = 0.0005  # per dollar traded in each fund
BORROW_PER_YEAR = 0.0025  # on the EFA short
ALPHA_SINGLE = 0.05
ALPHA_ROUND4 = 0.05 / 18


def parse_chart(obj: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    """(YYYYMMDD in the exchange's time zone, adjusted close) from a Yahoo chart response."""
    res = obj["chart"]["result"][0]
    off = int(res["meta"].get("gmtoffset", 0))
    ts = res["timestamp"]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    dates, px = [], []
    for t, a in zip(ts, adj, strict=True):
        if a is None:
            continue
        d = datetime.fromtimestamp(int(t) + off, tz=timezone.utc)
        dates.append(d.year * 10000 + d.month * 100 + d.day)
        px.append(float(a))
    dd = np.array(dates, dtype=np.int64)
    _, keep = np.unique(dd, return_index=True)
    return dd[keep], np.array(px)[keep]


def load(data_dir: Path = DATA_F) -> tuple[np.ndarray, np.ndarray]:
    """Common dates and a (days, 2) matrix of daily returns for IMTM and EFA; NaN before a fund exists."""
    parts = {}
    for t in FUNDS:
        path = data_dir / f"{t}.json"
        if not path.exists():
            raise SystemExit(f"missing {path}: run `python scripts/round3/fund.py download`")
        parts[t] = parse_chart(json.loads(path.read_text()))
    dates = parts["EFA"][0]
    ret = np.full((len(dates), 2), np.nan)
    for i, t in enumerate(FUNDS):
        d, p = parts[t]
        r = np.r_[np.nan, p[1:] / p[:-1] - 1.0]
        idx = np.searchsorted(dates, d)
        ok = (idx < len(dates)) & (dates[np.minimum(idx, len(dates) - 1)] == d)
        ret[idx[ok], i] = r[ok]
    return dates, ret


def month_ends(dates: np.ndarray) -> np.ndarray:
    m = dates // 100
    out: np.ndarray = np.flatnonzero(np.r_[m[1:] != m[:-1], True])
    return out


def strategy(dates: np.ndarray, ret: np.ndarray) -> np.ndarray:
    """Daily net returns of the gated, volatility-sized IMTM minus EFA spread."""
    ends = month_ends(dates)
    mkt = np.nan_to_num(ret[:, 1])
    starts = np.r_[0, ends[:-1] + 1]
    mm = np.array([np.prod(1.0 + mkt[a : b + 1]) - 1.0 for a, b in zip(starts, ends, strict=True)])
    spread = ret[:, 0] - ret[:, 1]
    rebal, ws = [], []
    for j in range(G - 1, len(ends)):
        d = int(ends[j])
        past = spread[d - N + 1 : d + 1]
        if d + 1 < N or not np.all(np.isfinite(past)):
            continue
        up = float(np.prod(1.0 + mm[j - G + 1 : j + 1]) - 1.0) > 0
        w = vol_scale(past) if up else 0.0
        rebal.append(d)
        ws.append([w, -w])
    return hold4(
        ret,
        np.array(rebal),
        np.array(ws),
        np.array([TRADE_COST, TRADE_COST]),
        np.array([0.0, BORROW_PER_YEAR / 12]),
    )


def monthly(dates: np.ndarray, daily: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    sel = np.isfinite(daily)
    d, r = dates[sel] // 100, daily[sel]
    months, idx = np.unique(d, return_index=True)
    return months, np.array([np.prod(1.0 + s) - 1.0 for s in np.split(r, idx[1:])])


def verdict(s: dict[str, Any]) -> dict[str, bool]:
    base = s["mean_month"] > 0 and s["years_up"] * 2 > s["years"]
    return {
        "passes": bool(base and s["p_one_sided"] < ALPHA_SINGLE),
        "passes_round4_bar": bool(base and s["p_one_sided"] < ALPHA_ROUND4),
    }


def figure(m: np.ndarray, r: np.ndarray, fm: np.ndarray, fr: np.ndarray) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    for months, rets, color, label in (
        (m, r, "#257de0", "Real funds: IMTM minus EFA"),
        (fm, fr, "#f47230", "French factors, as in round 4"),
    ):
        t = months // 100 + (months % 100 - 0.5) / 12
        ax.plot(t, np.cumprod(1.0 + rets), color=color, lw=2, label=label)
    ax.axhline(1.0, color="#9aa0a6", lw=0.8)
    ax.set_title("State-gated momentum: growth of $1 after costs", loc="left", fontsize=11)
    ax.set_ylabel("Value of $1")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e5e7eb", lw=0.6)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG)


def run() -> None:
    dates, ret = load()
    m, r = monthly(dates, strategy(dates, ret))
    s = summarise(m, r)
    french = json.loads((OUT4 / "gated_test.json").read_text())["monthly"]
    fmap = {int(a): float(b) for a, b in french}
    both = [i for i, x in enumerate(m) if int(x) in fmap]
    fr = np.array([fmap[int(m[i])] for i in both])
    rr = r[both]
    compare = {
        "months": len(both),
        "fund_ann_return": float(rr.mean() * 12),
        "french_ann_return": float(fr.mean() * 12),
        "correlation": float(np.corrcoef(rr, fr)[0, 1]) if len(both) > 2 else None,
    }
    save(
        OUT_F / "fund_test.json",
        {
            "rule": {"G": G, "N": N},
            "funds": FUNDS,
            "first_imtm_day": int(dates[np.isfinite(ret[:, 0])][0]),
            "source_md5": {
                f"{t}.json": hashlib.md5((DATA_F / f"{t}.json").read_bytes()).hexdigest()  # noqa: S324
                for t in FUNDS
            },
            "summary": s,
            "verdict": verdict(s),
            "same_months_as_french": compare,
            "monthly": [[int(a), float(b)] for a, b in zip(m, r, strict=True)],
        },
    )
    figure(m, r, m[both], fr)
    print(
        f"{s['first']}-{s['last']}: {s['ann_return']:.2%}/yr, Sharpe {s['sharpe']:.2f}, p {s['p_one_sided']:.4f}, "
        f"years up {s['years_up']}/{s['years']} -> {verdict(s)}"
    )
    print("same months:", json.dumps(compare))


def download(data_dir: Path = DATA_F) -> None:
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    for t in FUNDS:
        req = urllib.request.Request(CHART_URL.format(t=t, now=now), headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            (data_dir / f"{t}.json").write_bytes(resp.read())
        print("downloaded", t)


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download()
    else:
        run()
