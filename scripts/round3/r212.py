"""Round 212: India against emerging markets, as a sign for the Nifty (docs/round212_plan.md), idea 302.

At each month's last NSE trading day, the Nifty's dollar return over the twelve months before the current month, less
the EEM ETF's over the same span. Long the Nifty future while that is positive; otherwise flat or short. Traded at the
next close (METHOD rule 1).

Usage: python r212.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build, parse_ohlc, read
from r138 import daily, monthly, positions

OUT212 = ROOT / "results" / "round212"
N_TESTS212 = 302  # 301 tests to round 211, 1 idea here
ALPHA212 = 0.05 / N_TESTS212
FIT212 = (200901, 202012)
TEST212 = (202101, 202611)
DATA212 = ROOT / "data" / "eem212" / "eem.json"
MAX_GAP = 7
MAX_SKIP = 0.10
GRID212 = [{"low": "flat"}, {"low": "short"}]


def gap_days(a: int, b: int) -> int:
    da = date(a // 10000, a // 100 % 100, a % 100)
    db = date(b // 10000, b // 100 % 100, b % 100)
    return (db - da).days


def asof(dates: np.ndarray, vals: np.ndarray, d: int) -> float:
    """The latest finite value dated on or before d, no more than MAX_GAP calendar days old."""
    ok = np.isfinite(vals) & (vals > 0)
    dd, vv = dates[ok], vals[ok]
    k = int(np.searchsorted(dd, d, side="right")) - 1
    if k < 0 or gap_days(int(dd[k]), d) > MAX_GAP:
        return math.nan
    return float(vv[k])


def relative(nd: np.ndarray, nc: np.ndarray, fd: np.ndarray, fc: np.ndarray, ed: np.ndarray, ec: np.ndarray,
             a: int, b: int) -> float:  # fmt: skip
    """India's dollar return from day a to day b less EEM's."""
    n0, n1 = asof(nd, nc, a), asof(nd, nc, b)
    f0, f1 = asof(fd, fc, a), asof(fd, fc, b)
    e0, e1 = asof(ed, ec, a), asof(ed, ec, b)
    if not all(math.isfinite(x) for x in (n0, n1, f0, f1, e0, e1)):
        return math.nan
    return (n1 / f1) / (n0 / f0) - e1 / e0


def readings212() -> list[tuple[int, float]]:
    """(month's last NSE day t, +1 India ahead / -1 behind / NaN), over months t-13 end to t-1 end."""
    m = build("nifty")
    nd, nc = m.dates, m.close
    fd, _, fc = read("usdinr", ROOT / "data" / "india6")
    ed, _, ec = parse_ohlc(json.loads(DATA212.read_text()))
    mo = nd // 100
    months = np.unique(mo).tolist()
    ends = {q: int(nd[mo == q][-1]) for q in months}
    out = []
    for k, q in enumerate(months):
        if k < 13:
            out.append((ends[q], math.nan))
            continue
        r = relative(nd, nc, fd, fc, ed, ec, ends[months[k - 13]], ends[months[k - 1]])
        out.append((ends[q], math.nan if not math.isfinite(r) else (1.0 if r > 0 else -1.0)))
    return out


def main(stage: str) -> None:
    OUT212.mkdir(parents=True, exist_ok=True)
    reads = readings212()
    if stage == "check":
        fit = [s for d, s in reads if FIT212[0] <= d // 100 <= FIT212[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "india_ahead_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT212 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT212 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT212[0] <= d // 100 <= FIT212[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID212:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT212)
            _, xm = monthly(dates, mk, *FIT212)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT212 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT212 / "fit.json", {"grid": rows})
        save(OUT212 / "frozen.json", {"india_vs_em": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT212 / "frozen.json").read_text())["india_vs_em"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST212)
            _, xm = monthly(dates, mk, *TEST212)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA212),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT212 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
