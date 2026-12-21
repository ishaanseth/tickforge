"""Round 204: timing the Nifty with foreign investors' daily bond flows (docs/round204_plan.md), idea 294.

From round 183's NSDL pages, FPIs' daily net investment in debt; the sum of the last 20 usable figures against the
median of the previous 250 sums. Long the Nifty future when above, flat or short otherwise, read every 20 trading days
and traded at the next close (METHOD rule 1).

Usage: python r204.py check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import re
import sys
from typing import Any

import numpy as np
import r138
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r183 import DATA183, MONTHS, NUM, amount
from r190 import unheld

OUT204 = ROOT / "results" / "round204"
N_TESTS204 = 294  # 293 tests to round 203, 1 idea here
ALPHA204 = 0.05 / N_TESTS204
FIT204 = (201101, 202012)
TEST204 = (202101, 202611)
GRID204: list[dict[str, Any]] = [{"low": "flat"}, {"low": "short"}]
SUM_DAYS, HOLD, MEDIAN_DAYS, MIN_PAST = 20, 20, 250, 200
DEBT = re.compile(
    r"Debt[A-Za-z -]*? Stock Exchange "
    + " ".join([NUM] * 4)
    + r" Primary market & others "
    + " ".join([NUM] * 4)
    + r" Sub-total "
    + NUM
    + " "
    + NUM
    + " "
    + NUM
)
DATE = re.compile(r"^(\d{2})-([A-Z][a-z]{2})-(\d{4}) Equity ")


def parse_debt(text: str) -> dict[int, float]:
    """Reporting date (yyyymmdd) -> FPIs' net debt investment: every debt category's sub-total, rupees crore."""
    t = re.sub(r"<script.*?</script>", " ", text, flags=re.DOTALL)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t).replace("&nbsp;", " "))
    out = {}
    for chunk in re.split(r"(?=\d{2}-[A-Z][a-z]{2}-\d{4} Equity )", t):
        d = DATE.match(chunk)
        parts = [amount(m.group(11)) for m in DEBT.finditer(chunk)]
        if d and parts:
            out[int(d.group(3)) * 10000 + MONTHS[d.group(2)] * 100 + int(d.group(1))] = sum(parts)
    return out


def debt_sums() -> tuple[np.ndarray, np.ndarray]:
    """(reporting days, sum of the SUM_DAYS debt flows reported before that day)."""
    flows: dict[int, float] = {}
    for p in sorted(DATA183.glob("2*.html")):
        flows.update(parse_debt(p.read_text(errors="replace")))
    days = np.array(sorted(flows))
    f = np.array([flows[d] for d in days])
    out = np.full(len(days), np.nan)
    for i in range(SUM_DAYS, len(days)):
        out[i] = f[i - SUM_DAYS : i].sum()
    return days, out


def readings(days: np.ndarray, x: np.ndarray, hold: int) -> list[tuple[int, float]]:
    """(day, +1 up / -1 down / NaN) on every `hold`-th reporting day, against the previous MEDIAN_DAYS sums."""
    out = []
    for i in range(0, len(days), hold):
        past = x[max(0, i - MEDIAN_DAYS) : i]
        past = past[np.isfinite(past)]
        if not math.isfinite(x[i]) or len(past) < MIN_PAST:
            out.append((int(days[i]), math.nan))
        else:
            out.append((int(days[i]), 1.0 if x[i] > float(np.median(past)) else -1.0))
    return out


def series(reads: list[tuple[int, float]], low: str, lo: int, hi: int, scale: float,
           beta: float | None = None) -> tuple[np.ndarray, np.ndarray, float]:  # fmt: skip
    dates0 = build("nifty").dates
    dates, net, mk = r138.daily(r138.positions(dates0, reads, low), scale)
    ms, x = r138.monthly(dates, net, lo, hi)
    _, xm = r138.monthly(dates, mk, lo, hi)
    xb, b = excess_over_market(ms, x, xm, beta)
    return ms, xb, b


def main(stage: str) -> None:
    OUT204.mkdir(parents=True, exist_ok=True)
    days, x = debt_sums()
    if stage == "check":
        reads = readings(days, x, 1)
        fit = [s for d, s in reads if FIT204[0] <= d // 100 <= FIT204[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        res = {"fit_days": len(fit), "share_with_reading": share, "passes_plan_check": share >= 0.9}
        save(OUT204 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT204 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    reads = readings(days, x, HOLD)
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID204:
            ms, xb, beta = series(reads, g["low"], *FIT204, scale)
            skip = unheld(reads, ms)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= 0.10)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT204 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT204 / "fit.json", {"grid": rows})
        save(OUT204 / "frozen.json", {"fpi_debt": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT204 / "frozen.json").read_text())["fpi_debt"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {sc: series(reads, rule["low"], *TEST204, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA204),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT204 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
