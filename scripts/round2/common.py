"""Shared pieces of the round-2 strategy search (see docs/round2_plan.md)."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

from tickforge import costs  # noqa: E402

SCAN = Path(os.environ.get("TICKFORGE_SCAN", str(ROOT / "data" / "scan")))
OUT = ROOT / "results" / "round2"

FIT_DAYS = [
    "2019-01-30",
    "2019-03-27",
    "2019-07-30",
    "2019-08-30",
    "2019-10-18",
    "2019-10-30",
    "2019-12-30",
    "2020-01-30",
]
TEST_DAYS = [
    "2021-07-13",
    "2021-08-13",
    "2025-12-08",
    "2025-12-09",
    "2025-12-10",
    "2025-12-11",
    "2025-12-12",
    "2025-12-16",
    "2025-12-17",
    "2025-12-18",
    "2026-05-15",
    "2026-05-18",
    "2026-06-12",
]
N_IDEAS = 8
TICK = 0.01
Point = dict[str, Any]  # one grid point: parameter name -> value


def days(stage: str) -> list[str]:
    if stage == "fit":
        return FIT_DAYS
    if stage == "test":
        frozen = OUT / "frozen.json"
        if not frozen.exists():
            raise SystemExit("no frozen rules: commit results/round2/frozen.json before the test")
        return TEST_DAYS
    raise SystemExit(f"unknown stage {stage}")


def day_dir(day: str) -> Path:
    d = SCAN / day
    if not (d / "done").exists():
        raise SystemExit(f"{day} has not been scanned")
    return d


class Fees:
    """Per-share and per-dollar costs on one day, with no rebate."""

    def __init__(self, day: str) -> None:
        self.taker = costs.TAKER_FEE
        self.sec = costs.sec_fee_rate_iso(day)
        self.taf = costs.taf_per_share(day)

    def sell(self, px: np.ndarray, shares: np.ndarray) -> np.ndarray:
        """Regulatory fees on a sale of `shares` at `px`."""
        out: np.ndarray = self.sec * px * shares + self.taf * shares
        return out


def qualify(daily: np.ndarray, trades: np.ndarray) -> np.ndarray:
    """The plan's fit-day rule. daily, trades: (grid, days). Returns a bool per grid point."""
    traded = (trades > 0).sum(axis=1)
    return (traded >= 6) & (trades.mean(axis=1) >= 20) & ((daily > 0).sum(axis=1) >= 6)


def save(name: str, obj: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n")


def t_test(x: np.ndarray) -> tuple[float, float]:
    """One-sided t-test that the mean of daily profit is above zero."""
    from scipy import stats

    res = stats.ttest_1samp(x, 0.0, alternative="greater")
    return float(res.statistic), float(res.pvalue)


def run(
    name: str,
    stage: str,
    pts: list[Point],
    evaluate: Callable[[list[str], list[Point]], dict[str, Any]],
) -> None:
    """Fit: every grid point on the fit days, apply the plan's rule and save the choice.
    Test: the frozen point only, once, on the test days, judged against the plan's bar.

    `evaluate(days, pts)` returns {"daily": (pts, days), "count": (pts, days), "info": dict}.
    """
    day_list = days(stage)
    if stage == "fit":
        r = evaluate(day_list, pts)
        daily, count = r["daily"], r["count"]
        q = qualify(daily, count)
        med = np.median(daily, axis=1)
        best = int(np.argmax(np.where(q, med, -np.inf))) if q.any() else None
        top = np.argsort(-med)[:10]
        res = {
            "idea": name,
            "days": day_list,
            "grid_points": len(pts),
            "qualifying": int(q.sum()),
            "frozen": None
            if best is None
            else {**pts[best], "fit_daily": daily[best].tolist(), "fit_trades": count[best].tolist()},
            "best_by_median": [
                {
                    **pts[i],
                    "median": float(med[i]),
                    "total": float(daily[i].sum()),
                    "days_up": int((daily[i] > 0).sum()),
                    "trades_per_day": float(count[i].mean()),
                    "qualifies": bool(q[i]),
                }
                for i in top
            ],
            "share_of_points_with_positive_total": float((daily.sum(axis=1) > 0).mean()),
            "info": r.get("info", {}),
        }
        save(f"{name}_fit.json", res)
        np.savez_compressed(OUT / f"{name}_fit_grid.npz", daily=daily, count=count)
        print(name, "qualifying", int(q.sum()), "of", len(pts))
        for row in res["best_by_median"][:5]:
            print(row)
    else:
        frozen = json.loads((OUT / "frozen.json").read_text()).get(name)
        if frozen is None:
            raise SystemExit(f"{name} has no frozen rule; it failed on the fit days")
        pt = {k: frozen[k] for k in pts[0]}
        r = evaluate(day_list, [pt])
        d = r["daily"][0]
        t, p = t_test(d)
        res = {
            "idea": name,
            "rule": pt,
            "days": day_list,
            "daily": d.tolist(),
            "trades": r["count"][0].tolist(),
            "total": float(d.sum()),
            "days_up": int((d > 0).sum()),
            "t": t,
            "p_one_sided": p,
            "bar": 0.05 / N_IDEAS,
            "passes": bool(d.sum() > 0 and (d > 0).sum() > len(d) / 2 and p < 0.05 / N_IDEAS),
            "info": r.get("info", {}),
        }
        save(f"{name}_test.json", res)
        print(json.dumps({k: v for k, v in res.items() if k != "info"}, indent=1))
