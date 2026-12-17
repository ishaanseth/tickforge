"""Round 5's fourteen ideas on Indian index futures (docs/round5_plan.md), numbered 19 to 32.

    python r5ideas.py fit all     # tune on 17 Sep 2007 to 2016 -> results/round5/<idea>_fit.json
    python r5ideas.py test all    # run the frozen rules once on 2017 onwards -> results/round5/<idea>_test.json

Each evaluate(m, p) returns the rule's daily net return on market m, so the same code runs on
Nifty and, for the pre-sample check, on Sensex.
"""

from __future__ import annotations

import json
import sys
from itertools import product

import numpy as np
from r3common import Point, save
from r5common import (
    OUT5,
    Idea,
    Mkt,
    book,
    build,
    close_to_close,
    fit_idea,
    from_close,
    hold_between,
    test_idea,
    to_date,
    vol_scale,
    week_ends,
)

SIGNS = (1, -1)


def flat(m: Mkt) -> np.ndarray:
    out: np.ndarray = np.zeros(len(m.dates))
    return out


# 19. Weekday -------------------------------------------------------------------------------


def weekday(m: Mkt, p: Point) -> np.ndarray:
    dow = np.array([to_date(int(d)).weekday() for d in m.dates])
    return close_to_close(m, np.where(dow == p["day"], float(p["sign"]), 0.0))


# 20. Overnight or intraday -----------------------------------------------------------------


def overnight_intraday(m: Mkt, p: Point) -> np.ndarray:
    s, z = np.full(len(m.dates), float(p["sign"])), flat(m)
    return book(m, s, z) if p["leg"] == "overnight" else book(m, z, s)


# 21. Turn of the month ---------------------------------------------------------------------


def turn_of_month(m: Mkt, p: Point) -> np.ndarray:
    ym = m.dates // 100
    first = np.r_[True, ym[1:] != ym[:-1]]
    last = np.r_[ym[1:] != ym[:-1], True]
    from_start = np.zeros(len(ym), dtype=int)
    to_end = np.zeros(len(ym), dtype=int)
    for i in range(len(ym)):
        from_start[i] = 0 if first[i] else from_start[i - 1] + 1
    for i in range(len(ym) - 1, -1, -1):
        to_end[i] = 0 if last[i] else to_end[i + 1] + 1
    w = ((to_end < p["n_last"]) | (from_start < p["m_first"])).astype(float)
    return close_to_close(m, w)


# 22. Monthly expiry ------------------------------------------------------------------------


def expiry(m: Mkt, p: Point) -> np.ndarray:
    w = flat(m)
    for e in m.expiry:
        w[max(0, e - p["k"] + 1) : e + 1] = float(p["sign"])
    return close_to_close(m, w)


# 23. Pre-holiday ---------------------------------------------------------------------------


def pre_holiday(m: Mkt, p: Point) -> np.ndarray:
    return close_to_close(m, np.where(m.to_holiday < p["k"], float(p["sign"]), 0.0))


# 24. Halloween -----------------------------------------------------------------------------


def halloween(m: Mkt, p: Point) -> np.ndarray:
    mon = m.dates // 100 % 100
    winter = (mon >= 11) | (mon <= 4)
    return close_to_close(m, np.where(winter, 1.0, 0.0 if p["summer"] == "flat" else -1.0))


# 25. Time-series momentum ------------------------------------------------------------------


def tsmom(m: Mkt, p: Point) -> np.ndarray:
    L = p["L"]
    reb = week_ends(m.dates)
    reb = reb[reb >= max(L, 63)]
    size = np.array([np.sign(m.close[d] / m.close[d - L] - 1.0) * vol_scale(m.rc[d - 62 : d + 1]) for d in reb])
    return close_to_close(m, hold_between(m, reb, size))


# 26. Moving average ------------------------------------------------------------------------


def moving_average(m: Mkt, p: Point) -> np.ndarray:
    n = p["n"]
    c = np.cumsum(np.r_[0.0, m.close])
    ma = np.full(len(m.close), np.nan)
    ma[n - 1 :] = (c[n:] - c[:-n]) / n
    below = 0.0 if p["below"] == "flat" else -1.0
    pos = np.where(np.isfinite(ma), np.where(m.close > ma, 1.0, below), np.nan)
    return close_to_close(m, from_close(pos))


# 27. Buying after a big fall ---------------------------------------------------------------


def big_fall(m: Mkt, p: Point) -> np.ndarray:
    n = len(m.dates)
    w = np.full(n, np.nan)
    w[64:] = 0.0
    for t in range(64, n):
        sd = np.nanstd(m.rc[t - 63 : t], ddof=1)
        if np.isfinite(m.rc[t]) and m.rc[t] < -p["k"] * sd:
            w[t + 1 : t + 1 + p["h"]] = 1.0
    return close_to_close(m, w)


# 28. Bank Nifty against Nifty --------------------------------------------------------------


def bank_vs_nifty(m: Mkt, p: Point) -> np.ndarray:
    L = p["L"]
    spread = m.bank_rc - m.rc
    have = np.isfinite(m.bank_rc)
    if not have.any():
        return np.full(len(m.dates), np.nan)
    start = int(np.argmax(have))
    reb = week_ends(m.dates)
    reb = reb[reb >= start + max(L, 63)]
    sign = 1.0 if p["mode"] == "momentum" else -1.0
    size = np.array(
        [sign * np.sign(np.nansum(spread[d - L + 1 : d + 1])) * vol_scale(spread[d - 62 : d + 1]) for d in reb]
    )
    w = hold_between(m, reb, size)
    bank = close_to_close(m, w, "bank", np.where(have, m.bank_rc, 0.0))
    out: np.ndarray = bank + close_to_close(m, -w)
    return out


# 29. Volatility-managed Nifty --------------------------------------------------------------


def vol_managed(m: Mkt, p: Point) -> np.ndarray:
    N = p["N"]
    reb = week_ends(m.dates)
    reb = reb[reb >= N]
    size = np.array([vol_scale(m.rc[d - N + 1 : d + 1]) for d in reb])
    return close_to_close(m, hold_between(m, reb, size))


# 30. Following the US ----------------------------------------------------------------------


def follow_us(m: Mkt, p: Point) -> np.ndarray:
    u, sd = m.us_ret, m.us_sd
    have = np.isfinite(u) & np.isfinite(sd)
    big = np.abs(np.nan_to_num(u)) > np.nan_to_num(sd) if p["when"] == "large" else np.ones(len(u), dtype=bool)
    sign = 1.0 if p["mode"] == "follow" else -1.0
    w_in = np.where(have, np.where(big, sign * np.sign(np.nan_to_num(u)), 0.0), np.nan)
    w_on = np.where(have, 0.0, np.nan)
    return book(m, w_on, w_in)


# 31. Opening gaps --------------------------------------------------------------------------


def gaps(m: Mkt, p: Point) -> np.ndarray:
    g = np.nan_to_num(m.ro)
    sign = 1.0 if p["mode"] == "follow" else -1.0
    w_in = np.where(np.abs(g) > p["k"], sign * np.sign(g), 0.0)
    return book(m, flat(m), w_in)


# 32. High India VIX ------------------------------------------------------------------------


def high_vix(m: Mkt, p: Point) -> np.ndarray:
    v = m.vix
    n = len(v)
    w = np.full(n, np.nan)
    have = np.flatnonzero(np.isfinite(v))
    if len(have) < 250:
        return w
    first = have[249]
    w[first + 1 :] = 0.0
    for t in range(first, n):
        past = v[max(0, t - 400) : t + 1]
        past = past[np.isfinite(past)][-250:]
        if np.isfinite(v[t]) and v[t] >= np.quantile(past, p["q"]):
            w[t + 1 : t + 1 + p["h"]] = 1.0
    return close_to_close(m, w)


def grid(**axes: tuple[object, ...]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


IDEAS: dict[str, Idea] = {
    "weekday": Idea(grid(day=(0, 1, 2, 3, 4), sign=SIGNS), weekday, pre_sample=True, uses_open=False),
    "overnight_intraday": Idea(
        grid(leg=("overnight", "intraday"), sign=SIGNS), overnight_intraday, pre_sample=True, uses_open=True
    ),
    "turn_of_month": Idea(grid(n_last=(1, 2, 3), m_first=(1, 3)), turn_of_month, pre_sample=True, uses_open=False),
    "expiry": Idea(grid(k=(1, 3, 5), sign=SIGNS), expiry, pre_sample=False, uses_open=False),
    "pre_holiday": Idea(grid(k=(1, 2), sign=SIGNS), pre_holiday, pre_sample=True, uses_open=False),
    "halloween": Idea(grid(summer=("flat", "short")), halloween, pre_sample=True, uses_open=False),
    "tsmom": Idea(grid(L=(20, 60, 120, 250)), tsmom, pre_sample=True, uses_open=False),
    "moving_average": Idea(
        grid(n=(50, 100, 200), below=("flat", "short")), moving_average, pre_sample=True, uses_open=False
    ),
    "big_fall": Idea(grid(k=(1.5, 2.0, 2.5), h=(1, 5)), big_fall, pre_sample=True, uses_open=False),
    "bank_vs_nifty": Idea(
        grid(L=(5, 20, 60), mode=("momentum", "reversal")), bank_vs_nifty, pre_sample=False, uses_open=False
    ),
    "vol_managed": Idea(grid(N=(21, 63)), vol_managed, pre_sample=True, uses_open=False),
    "follow_us": Idea(grid(mode=("follow", "fade"), when=("all", "large")), follow_us, pre_sample=True, uses_open=True),
    "gaps": Idea(grid(k=(0.003, 0.007), mode=("follow", "fade")), gaps, pre_sample=True, uses_open=True),
    "high_vix": Idea(grid(q=(0.8, 0.9), h=(5, 20)), high_vix, pre_sample=False, uses_open=False),
}
assert len(IDEAS) == 14


def main(stage: str, which: str) -> None:
    names = list(IDEAS) if which == "all" else [which]
    nifty = build("nifty")
    if stage == "fit":
        sensex = build("sensex")
        for name in names:
            out = fit_idea(name, IDEAS[name], nifty, sensex)
            save(OUT5 / f"{name}_fit.json", out)
            fz = out["frozen"]
            print(
                name,
                "qualifying",
                out.get("qualifying", 0),
                "of",
                out.get("grid_points", 0),
                "frozen",
                fz and {k: fz[k] for k in IDEAS[name].grid[0]},
            )
        return
    if stage == "test":
        fz_path = OUT5 / "frozen.json"
        if not fz_path.exists():
            raise SystemExit("no frozen rules: commit results/round5/frozen.json before the test")
        frozen = json.loads(fz_path.read_text())
        for name in names:
            if name not in frozen:
                print(name, "has no frozen rule; not tested")
                continue
            out = test_idea(name, IDEAS[name], frozen[name], nifty)
            save(OUT5 / f"{name}_test.json", out)
            keys = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
            print(name, json.dumps({k: out[k] for k in keys}), "passes" if out["passes"] else "does not pass")
        return
    raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "all")
