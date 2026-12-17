"""Round 21: the moon and Nifty futures (docs/round21_plan.md), idea 85.

Round 5's machine, unchanged. Long Nifty futures on days near a new moon, and in one mode short on days near
a full moon, from the mean synodic month.

Usage: python r21.py fit | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
from r3common import ROOT, Point, save
from r5common import Idea, Mkt, build, close_to_close, fit_idea, test_idea, to_date
from r5ideas import grid

OUT21 = ROOT / "results" / "round21"
N_TESTS21 = 85  # 84 tests in rounds 1 to 20 and the fund test, 1 idea here
ALPHA21 = 0.05 / N_TESTS21
SYNODIC = 29.530588853  # days, the mean synodic month
EPOCH = 2451550.09766  # Julian day of the mean new moon of 6 Jan 2000 (Meeus, Astronomical Algorithms, ch. 49)
CLOSE_UTC = 10.0 / 24.0  # India's close, 15:30 IST


def julian_day(d: int) -> float:
    """Julian day at India's close on yyyymmdd d."""
    return to_date(d).toordinal() + 1721424.5 + CLOSE_UTC


def moon_age(dates: np.ndarray) -> np.ndarray:
    """Days since the last mean new moon, at each day's close."""
    jd = np.array([julian_day(int(d)) for d in dates])
    out: np.ndarray = np.mod(jd - EPOCH, SYNODIC)
    return out


def moon_position(dates: np.ndarray, k: float, mode: str) -> np.ndarray:
    age = moon_age(dates)
    near_new = np.minimum(age, SYNODIC - age) <= k
    near_full = np.abs(age - SYNODIC / 2) <= k
    short = -1.0 if mode == "long_short" else 0.0
    out: np.ndarray = np.where(near_new, 1.0, np.where(near_full, short, 0.0))
    return out


def moon(m: Mkt, p: Point) -> np.ndarray:
    return close_to_close(m, moon_position(m.dates, float(p["k"]), str(p["mode"])))


IDEA21 = Idea(grid(k=(3, 7), mode=("long_flat", "long_short")), moon, pre_sample=True, uses_open=False)


def passes21(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA21)


def main(stage: str) -> None:
    OUT21.mkdir(parents=True, exist_ok=True)
    nifty = build("nifty")
    if stage == "fit":
        out = fit_idea("moon", IDEA21, nifty, build("sensex"))
        save(OUT21 / "moon_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {**{k: fz[k] for k in ("k", "mode")}, "params": ["k", "mode"],
                                          "beta": fz["beta"], "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT21 / "frozen.json", {"moon": frozen})
        for r in out["grid"]:
            pre = r.get("pre_sample", {}).get("ann_return", float("nan"))
            print(r["k"], r["mode"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 2), round(pre, 4), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT21 / "frozen.json").read_text())["moon"]
        if rule is None:
            raise SystemExit("nothing frozen")
        out = test_idea("moon", IDEA21, rule, nifty)
        out["bar"], out["passes"] = ALPHA21, passes21(out)
        save(OUT21 / "moon_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(out["checks"], indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
