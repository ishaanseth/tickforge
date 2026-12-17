"""One-shot non-US test of round 3's rule 13 on 21 country markets.

See docs/intl_test_plan.md, which fixes every choice here and was committed
before this script first ran on the data. Kenneth French publishes no non-US
industry portfolios, so the frozen rule ranks country market returns instead.

    python scripts/round3/intl.py   # writes results/intl/ and the figure
"""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
from r3common import BORROW_PER_YEAR, DATA, INDUSTRY_COST, ROOT, save, summarise

ZIP = "F-F_International_Countries.zip"
OUT = ROOT / "results" / "intl"
FIG = ROOT / "docs" / "figures" / "intl_test.png"

L = 12  # formation months, ending one month before the decision
BETA_MONTHS = 36
HISTORY = 48  # earlier monthly returns a country needs to enter a ranking
VOL_MONTHS = 12
VOL_TARGET = 0.10
CAP = 2.0
MIN_COUNTRIES = 8
ALPHA_SINGLE = 0.05
ALPHA_ROUND3 = 0.05 / 13


def parse_dat(text: str) -> tuple[np.ndarray, np.ndarray]:
    """(yyyymm, Mkt) from the first table of a country file: dollar returns, decimal, NaN if missing."""
    months: list[int] = []
    vals: list[float] = []
    started = False
    for line in text.splitlines():
        cells = line.split()
        if cells and len(cells[0]) == 6 and cells[0].isdigit():
            started = True
            months.append(int(cells[0]))
            vals.append(float(cells[1]))
        elif started:
            break
    v = np.array(vals, dtype=float)
    v[v <= -99.99] = np.nan
    return np.array(months, dtype=np.int64), v / 100.0


def load(path: Path) -> tuple[np.ndarray, list[str], np.ndarray]:
    """Months, country names and a (months, countries) return matrix, NaN where a country has no data."""
    with zipfile.ZipFile(path) as z:
        tables = {Path(n).stem: parse_dat(z.read(n).decode("latin-1")) for n in sorted(z.namelist())}
    months = np.unique(np.concatenate([m for m, _ in tables.values()]))
    names = sorted(tables)
    ret = np.full((len(months), len(names)), np.nan)
    for i, n in enumerate(names):
        m, v = tables[n]
        ret[np.searchsorted(months, m), i] = v
    return months, names, ret


def k_for(n: int) -> int:
    """Top and bottom 10 of 49 industries, scaled to n countries, at least 2."""
    return max(2, int(np.floor(n * 10 / 49 + 0.5)))


def weights(ret: np.ndarray, j: int) -> np.ndarray | None:
    """Scaled long-short weights chosen at the end of month j, from months up to j only."""
    if j < HISTORY:
        return None
    hist = ret[j - HISTORY : j]  # months j-48 .. j-1
    ok = np.all(np.isfinite(hist), axis=0)
    n = int(ok.sum())
    if n < MIN_COUNTRIES:
        return None
    mkt = np.nanmean(ret[: j + 1], axis=1)
    x = mkt[j - BETA_MONTHS : j]
    y = ret[j - BETA_MONTHS : j][:, ok]
    xc = x - x.mean()
    beta = (xc @ (y - y.mean(axis=0))) / (xc @ xc)
    form = np.prod(1.0 + ret[j - L : j][:, ok], axis=0) - 1.0
    form_m = float(np.prod(1.0 + mkt[j - L : j]) - 1.0)
    score = np.full(ret.shape[1], np.nan)
    score[ok] = form - beta * form_m
    k = k_for(n)
    order = np.flatnonzero(ok)[np.argsort(score[ok], kind="stable")]
    w = np.zeros(ret.shape[1])
    w[order[-k:]] = 1.0 / k
    w[order[:k]] = -1.0 / k
    past = np.nan_to_num(ret[j - VOL_MONTHS + 1 : j + 1]) @ w
    vol = float(np.std(past, ddof=1) * np.sqrt(12))
    return w * (min(VOL_TARGET / vol, CAP) if vol > 0 else 0.0)


def backtest(months: np.ndarray, ret: np.ndarray, cost: float, borrow: float) -> tuple[np.ndarray, np.ndarray]:
    """Net monthly returns of holding each month's weights over the next month."""
    out_m, out_r = [], []
    prev = np.zeros(ret.shape[1])
    started = False
    for j in range(len(months) - 1):
        w = weights(ret, j)
        if w is None:
            if not started:
                continue
            w = np.zeros(ret.shape[1])
        started = True
        r = float(np.nan_to_num(ret[j + 1]) @ w)
        r -= cost * float(np.abs(w - prev).sum()) + borrow / 12 * float(np.abs(np.minimum(w, 0.0)).sum())
        out_m.append(int(months[j + 1]))
        out_r.append(r)
        prev = w
    return np.array(out_m, dtype=np.int64), np.array(out_r)


def verdict(s: dict[str, Any]) -> dict[str, bool]:
    base = s["mean_month"] > 0 and s["years_up"] * 2 > s["years"]
    return {
        "passes": bool(base and s["p_one_sided"] < ALPHA_SINGLE),
        "passes_round3_bar": bool(base and s["p_one_sided"] < ALPHA_ROUND3),
    }


def figure(months: np.ndarray, r: np.ndarray) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = months // 100 + (months % 100 - 0.5) / 12
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    ax.plot(t, np.cumprod(1.0 + r), color="#257de0", lw=2)
    ax.axhline(1.0, color="#9aa0a6", lw=0.8)
    ax.set_yscale("log")
    ax.set_yticks([1.0, 1.5, 2.0, 3.0])
    ax.set_yticklabels(["$1", "$1.50", "$2", "$3"])
    ax.minorticks_off()
    ax.set_title("Rule 13 on 21 country markets: growth of $1 after costs", loc="left", fontsize=11)
    ax.set_ylabel("Value of $1 (log scale)")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e5e7eb", lw=0.6)
    fig.tight_layout()
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG)


def main() -> None:
    path = DATA / "intl" / ZIP
    if not path.exists():
        raise SystemExit(f"missing {path}: download {ZIP} from Kenneth French's data library")
    months, names, ret = load(path)
    m, r = backtest(months, ret, INDUSTRY_COST, BORROW_PER_YEAR)
    _, r2 = backtest(months, ret, 2 * INDUSTRY_COST, 2 * BORROW_PER_YEAR)
    s, s2 = summarise(m, r), summarise(m, r2)
    decades = {}
    for lo in range(1970, 2030, 10):
        sel = (m // 100 >= lo) & (m // 100 < lo + 10)
        if sel.sum() >= 24:
            decades[f"{lo}s"] = summarise(m[sel], r[sel])
    save(
        OUT / "countries_test.json",
        {
            "countries": names,
            "source_md5": {ZIP: hashlib.md5(path.read_bytes()).hexdigest()},  # noqa: S324
            "summary": s,
            "verdict": verdict(s),
            "double_cost": {"summary": s2, "verdict": verdict(s2)},
            "by_decade": decades,
            "monthly": [[int(a), float(b)] for a, b in zip(m, r, strict=True)],
        },
    )
    figure(m, r)
    print(
        f"{s['first']}-{s['last']}: {s['ann_return']:.2%}/yr, Sharpe {s['sharpe']:.2f}, p {s['p_one_sided']:.4f}, "
        f"years up {s['years_up']}/{s['years']} -> {verdict(s)}"
    )
    print(f"double cost: {s2['ann_return']:.2%}/yr, p {s2['p_one_sided']:.4f} -> {verdict(s2)}")
    for k, v in decades.items():
        print(f"  {k}: {v['ann_return']:.2%}/yr Sharpe {v['sharpe']:.2f}")


if __name__ == "__main__":
    main()
