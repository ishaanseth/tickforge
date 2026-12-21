"""Round 183: following foreign investors' daily flows into Indian shares (docs/round183_plan.md), idea 273.

Long the Nifty future when the sum of FPIs' last 5 reported daily net equity flows (NSDL) is above its median of the
previous 250 days, short otherwise; read every H trading days and traded at the next close (METHOD rule 1).

Usage: python r183.py check | fit | gross | test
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

OUT183 = ROOT / "results" / "round183"
DATA183 = ROOT / "data" / "fpi183"
SUM_DAYS = 5
N_TESTS183 = 273  # 272 tests to round 182, 1 idea here
ALPHA183 = 0.05 / N_TESTS183
FIT183 = (201101, 202012)
TEST183 = (202101, 202611)
MEDIAN_DAYS, MIN_MEDIAN = 250, 200
GRID183: list[dict[str, Any]] = [{"hold": 1}, {"hold": 5}]


MONTHS = {m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
                                            "Nov", "Dec"))}  # fmt: skip
NUM = r"(\(?-?[\d,]+\.\d+\)?)"
ROW = re.compile(r"(\d{2})-([A-Z][a-z]{2})-(\d{4}) Equity Stock Exchange " + NUM + " " + NUM + " " + NUM)


def amount(v: str) -> float:
    v = v.replace(",", "")
    return -float(v.strip("()")) if v.startswith("(") else float(v)


def parse_month(text: str) -> dict[int, float]:
    """Reporting date (yyyymmdd) -> FPIs' net equity investment through the stock exchanges, rupees crore."""
    t = re.sub(r"<script.*?</script>", " ", text, flags=re.DOTALL)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t).replace("&nbsp;", " "))
    return {int(m.group(3)) * 10000 + MONTHS[m.group(2)] * 100 + int(m.group(1)): amount(m.group(6))
            for m in ROW.finditer(t)}  # fmt: skip


def flow_sums() -> tuple[np.ndarray, np.ndarray]:
    """(reporting days, sum of the SUM_DAYS flows reported before that day), so a day's value uses only figures
    reported on earlier days (docs/round183_plan.md)."""
    flows: dict[int, float] = {}
    for p in sorted(DATA183.glob("2*.html")):
        flows.update(parse_month(p.read_text(errors="replace")))
    days = np.array(sorted(flows))
    f = np.array([flows[d] for d in days])
    out = np.full(len(days), np.nan)
    for i in range(SUM_DAYS, len(days)):
        out[i] = f[i - SUM_DAYS : i].sum()
    return days, out


def readings(days: np.ndarray, x: np.ndarray, hold: int) -> list[tuple[int, float]]:
    """(day, +1 up / -1 down / NaN) on every `hold`-th file day, against the previous MEDIAN_DAYS days."""
    out = []
    for i in range(0, len(days), hold):
        past = x[max(0, i - MEDIAN_DAYS) : i]
        past = past[np.isfinite(past)]
        if not math.isfinite(x[i]) or len(past) < MIN_MEDIAN:
            out.append((int(days[i]), math.nan))
        else:
            out.append((int(days[i]), 1.0 if x[i] > float(np.median(past)) else -1.0))
    return out


def series(dates0: np.ndarray, reads: list[tuple[int, float]], lo: int, hi: int, scale: float,
           beta: float | None = None) -> tuple[np.ndarray, np.ndarray, float]:  # fmt: skip
    dates, net, mk = r138.daily(r138.positions(dates0, reads, "short"), scale)
    ms, x = r138.monthly(dates, net, lo, hi)
    _, xm = r138.monthly(dates, mk, lo, hi)
    xb, b = excess_over_market(ms, x, xm, beta)
    return ms, xb, b


def main(stage: str) -> None:
    OUT183.mkdir(parents=True, exist_ok=True)
    days, x = flow_sums()
    dates0 = build("nifty").dates
    if stage == "check":
        reads = readings(days, x, 1)
        fit = [s for d, s in reads if FIT183[0] <= d // 100 <= FIT183[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        res = {"fit_days": len(fit), "share_with_reading": share, "passes_plan_check": share >= 0.9}
        save(OUT183 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT183 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID183:
            reads = readings(days, x, g["hold"])
            ms, xb, beta = series(dates0, reads, *FIT183, scale)
            fmo = {d // 100 for d, s in reads if FIT183[0] <= d // 100 <= FIT183[1] and math.isfinite(s)}
            skip = 1 - len(fmo) / len(ms)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= 0.10)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT183 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT183 / "fit.json", {"grid": rows})
        save(OUT183 / "frozen.json", {"fpi_daily": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT183 / "frozen.json").read_text())["fpi_daily"]
        if rule is None:
            raise SystemExit("nothing frozen")
        reads = readings(days, x, int(rule["hold"]))
        beta = float(rule["beta"])
        xs = {sc: series(dates0, reads, *TEST183, sc, beta) for sc in (1.0, 1.5, 2.0)}
        ms = xs[1.0][0]
        out = {"rule": {"hold": rule["hold"]}, "beta": beta, **judge(ms, xs[1.0][1], xs[1.5][1], ALPHA183),
               "double_costs": summarise(ms, xs[2.0][1]),
               "monthly": [[int(a), float(v)] for a, v in zip(ms, xs[1.0][1], strict=True)]}  # fmt: skip
        save(OUT183 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
