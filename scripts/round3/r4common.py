"""Shared pieces of round 4 (see docs/round4_plan.md): regional daily factors from Kenneth French's library.

Round 4 trades Europe, Japan and Asia Pacific ex Japan and reads North America only
as a signal. It reuses round 3's parser and statistics.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from r3common import (
    BASE_URL,
    NW_LAGS,
    ROOT,
    Point,
    excess_over_market,
    monthly,
    parse_table,
    qualifies,
    save,
    summarise,
)

DATA4 = ROOT / "data" / "french" / "regions"
OUT4 = ROOT / "results" / "round4"

TRADED = ["Europe", "Japan", "Asia_Pacific_ex_Japan"]
SIGNAL = "North_America"
REGIONS = [*TRADED, SIGNAL]
FACTORS = ["SMB", "HML", "RMW", "CMA", "WML"]


def files(region: str) -> tuple[str, str]:
    mom = "MOM" if region == "Asia_Pacific_ex_Japan" else "Mom"
    return f"{region}_5_Factors_Daily_CSV.zip", f"{region}_{mom}_Factor_Daily_CSV.zip"


FIT4 = (19900101, 20061231)
TEST_START4 = 20070101
N_IDEAS4 = 18  # 13 in rounds 1 to 3, the non-US test, and 4 here
ALPHA4 = 0.05 / N_IDEAS4
assert NW_LAGS == 6

FUTURES_COST = 0.0002
FACTOR_TRADE_COST = 0.0010
FACTOR_HOLD_PER_MONTH = {"SMB": 0.0015, "HML": 0.0015, "RMW": 0.0015, "CMA": 0.0015, "WML": 0.0050}
DAYS_PER_MONTH = 21
VOL_TARGET = 0.10
CAP = 2.0


@dataclass
class Data4:
    dates: np.ndarray  # int YYYYMMDD, common to all files
    mkt: np.ndarray  # (days, 3) excess market return of each traded region
    fac: np.ndarray  # (days, 15) the five factors of each traded region, region-major
    na: np.ndarray  # (days, 5) North America's five factors (signal only)

    def month_ends(self) -> np.ndarray:
        m = self.dates // 100
        out: np.ndarray = np.flatnonzero(np.r_[m[1:] != m[:-1], True])
        return out

    @property
    def fac_names(self) -> list[str]:
        return [f"{r}:{f}" for r in TRADED for f in FACTORS]


def _read(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        return z.read(z.namelist()[0]).decode("latin-1")


def load_region(region: str, data_dir: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(dates, Mkt-RF, five factors SMB HML RMW CMA WML) of one region on the days both files share."""
    f5, fm = (data_dir / f for f in files(region))
    for f in (f5, fm):
        if not f.exists():
            raise SystemExit(f"missing {f}: run `make data-regions`")
    d5, h5, v5 = parse_table(_read(f5))
    dm, _, vm = parse_table(_read(fm))
    common = np.intersect1d(d5, dm)
    a, b = np.searchsorted(d5, common), np.searchsorted(dm, common)
    cols = [h5.index(c) for c in ("SMB", "HML", "RMW", "CMA")]
    fac = np.column_stack([v5[a][:, cols], vm[b, 0]])
    return common, v5[a, h5.index("Mkt-RF")], fac


def load4(data_dir: Path = DATA4) -> Data4:
    parts = {r: load_region(r, data_dir) for r in REGIONS}
    common = parts[REGIONS[0]][0]
    for r in REGIONS[1:]:
        common = np.intersect1d(common, parts[r][0])
    pick = {r: np.searchsorted(parts[r][0], common) for r in REGIONS}
    return Data4(
        dates=common,
        mkt=np.column_stack([parts[r][1][pick[r]] for r in TRADED]),
        fac=np.column_stack([parts[r][2][pick[r]] for r in TRADED]),
        na=parts[SIGNAL][2][pick[SIGNAL]],
    )


def md5s4(data_dir: Path = DATA4) -> dict[str, str]:
    out = {}
    for r in REGIONS:
        for f in files(r):
            out[f] = hashlib.md5((data_dir / f).read_bytes()).hexdigest()  # noqa: S324
    return out


def hold4(
    ret: np.ndarray, rebal: np.ndarray, weights: np.ndarray, trade_cost: np.ndarray, hold_per_month: np.ndarray
) -> np.ndarray:
    """Daily net returns of holding weights[k] from the day after rebal[k] until the next rebalance.

    trade_cost[i] is charged per unit of |change in weight i| on the first day held;
    hold_per_month[i] per unit of |weight i| on every day held, as hold_per_month / 21.
    Days before the first rebalance are NaN; a missing return counts as 0.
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
        seg -= float(np.abs(w) @ hold_per_month) / DAYS_PER_MONTH
        seg[0] -= float(np.abs(w - prev) @ trade_cost)
        out[d + 1 : end] = seg
        prev = w
    return out


def vol_scale(past: np.ndarray, days_per_year: int = 252) -> float:
    """Leverage that sizes a return series to VOL_TARGET from its past, capped at CAP."""
    vol = float(np.std(past, ddof=1) * np.sqrt(days_per_year)) if len(past) > 1 else 0.0
    return min(VOL_TARGET / vol, CAP) if vol > 0 else 0.0


def series4(
    data: Data4, daily: np.ndarray, lo: int, hi: int, vs_market: bool, beta: float | None = None
) -> tuple[np.ndarray, np.ndarray, float | None]:
    months, r = monthly(data.dates, daily, lo, hi)
    if not vs_market:
        return months, r, None
    ew = np.nanmean(data.mkt, axis=1)
    _, m = monthly(data.dates, np.where(np.isfinite(daily), ew, np.nan), lo, hi)
    x, b = excess_over_market(months, r, m, beta)
    return months, x, b


def passes4(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA4)


Evaluate4 = Callable[[Data4, Point], np.ndarray]


def run4(name: str, stage: str, grid: list[Point], evaluate: Evaluate4, vs_market: bool, data: Data4) -> None:
    if stage == "fit":
        rows = []
        for p in grid:
            months, r, b = series4(data, evaluate(data, p), *FIT4, vs_market)
            s = summarise(months, r)
            rows.append({**p, **s, "beta": b, "qualifies": qualifies(s)})
        ok = [x for x in rows if x["qualifies"]]
        frozen = max(ok, key=lambda x: x["sharpe"]) if ok else None
        save(
            OUT4 / f"{name}_fit.json",
            {
                "idea": name,
                "fit": list(FIT4),
                "grid_points": len(grid),
                "qualifying": len(ok),
                "frozen": frozen,
                "grid": rows,
                "data_first_day": int(data.dates[0]),
                "data_last_day": int(data.dates[-1]),
                "sources_md5": md5s4(),
            },
        )
        print(name, "qualifying", len(ok), "of", len(grid), "frozen", frozen and {k: frozen[k] for k in grid[0]})
        return
    if stage == "test":
        fz = OUT4 / "frozen.json"
        if not fz.exists():
            raise SystemExit("no frozen rules: commit results/round4/frozen.json before the test")
        rule = json.loads(fz.read_text()).get(name)
        if rule is None:
            print(name, "has no frozen rule; not tested")
            return
        p = {k: rule[k] for k in rule["params"]}
        daily = evaluate(data, p)
        hi = int(data.dates[-1])
        months, r, _ = series4(data, daily, TEST_START4, hi, vs_market, rule.get("beta"))
        s = summarise(months, r)
        save(
            OUT4 / f"{name}_test.json",
            {
                "idea": name,
                "rule": p,
                "test": [TEST_START4, hi],
                **s,
                "bar": ALPHA4,
                "passes": passes4(s),
                "monthly": [[int(a), float(b)] for a, b in zip(months, r, strict=True)],
            },
        )
        print(name, json.dumps({k: s[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years")}))
        print(name, "passes" if passes4(s) else "does not pass")
        return
    raise SystemExit(f"unknown stage {stage}")


def download(data_dir: Path = DATA4) -> None:
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    for r in REGIONS:
        for f in files(r):
            dest = data_dir / f
            if dest.exists():
                continue
            with urllib.request.urlopen(BASE_URL + f, timeout=120) as resp:  # noqa: S310
                dest.write_bytes(resp.read())
            print("downloaded", f)
    save(OUT4 / "source_md5.json", md5s4(data_dir))


if __name__ == "__main__":
    download()
