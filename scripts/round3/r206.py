"""Round 206: timing the Nifty with the number of new listings (docs/round206_plan.md), idea 296.

New listings (an EQ symbol and ISIN never seen before in NSE's share files) over the last 6 months. Long the Nifty
future while that count is at or below the median of the previous 24 monthly readings; otherwise flat or short. Read at
a month's last close, traded at the next close (METHOD rule 1).

Usage: python r206.py check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import sys
import zipfile
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import build
from r138 import daily, monthly, positions

OUT206 = ROOT / "results" / "round206"
CM206 = ROOT / "data" / "nsecm" / "cm"
N_TESTS206 = 296  # 295 tests to round 205, 1 idea here
ALPHA206 = 0.05 / N_TESTS206
FIT206 = (201501, 202012)
TEST206 = (202101, 202611)
HISTORY, MIN_HISTORY = 24, 20
WINDOW, MAX_PER_DAY = 6, 10
FIRST_ISIN, LEARN_UNTIL = 20110622, 20120621
CACHE206 = ROOT / "data" / "india" / "listings206.json"
MAX_SKIP = 0.10
GRID206 = [{"low": "flat"}, {"low": "short"}]


def readings206(vals: dict[int, tuple[int, float]]) -> list[tuple[int, float]]:
    """(yyyymmdd read, +1 light / -1 heavy / NaN) per month; light is at or below the previous HISTORY months' median."""
    out: list[tuple[int, float]] = []
    ms = sorted(vals)
    for k, m in enumerate(ms):
        d, v = vals[m]
        past = [vals[x][1] for x in ms[max(0, k - HISTORY) : k] if math.isfinite(vals[x][1])]
        if math.isfinite(v) and len(past) >= MIN_HISTORY:
            out.append((d, 1.0 if v <= float(np.median(past)) else -1.0))
        else:
            out.append((d, math.nan))
    return out


def eq_pairs(text: str) -> list[tuple[str, str]]:
    """(symbol, ISIN) of the EQ rows of a share file with ISINs, either format."""
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows, [])]
    if "SERIES" in head and "ISIN" in head:
        s, r, i = head.index("SYMBOL"), head.index("SERIES"), head.index("ISIN")
    elif "SctySrs" in head:
        s, r, i = head.index("TckrSymb"), head.index("SctySrs"), head.index("ISIN")
    else:
        return []
    return [(x[s].strip(), x[i].strip()) for x in rows if len(x) > max(s, r, i) and x[r].strip() == "EQ"]


def new_listings() -> dict[int, int]:
    """yyyymmdd -> new company-share listings that day (INE ISINs; symbol and ISIN both unseen), from LEARN_UNTIL on."""
    if CACHE206.exists():
        return {int(k): v for k, v in json.loads(CACHE206.read_text()).items()}
    seen_sym: set[str] = set()
    seen_isin: set[str] = set()
    out = {}
    for p in sorted(CM206.glob("*.zip")):
        day = int(p.stem)
        if day < FIRST_ISIN:
            continue
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            pairs = eq_pairs(z.read(name).decode("utf-8", "replace"))
        new = sum(1 for sym, isin in pairs if isin.startswith("INE") and sym not in seen_sym and isin not in seen_isin)
        if day > LEARN_UNTIL:
            out[day] = new if new <= MAX_PER_DAY else 0
        for sym, isin in pairs:
            seen_sym.add(sym)
            seen_isin.add(isin)
    CACHE206.write_text(json.dumps(out))
    return out


def monthly_listings() -> dict[int, tuple[int, float]]:
    """yyyymm -> (yyyymmdd of the month's last share-file day, new listings over the last WINDOW months)."""
    daily = new_listings()
    by_month: dict[int, tuple[int, int]] = {}
    for d in sorted(daily):
        m = d // 100
        last, n = by_month.get(m, (d, 0))
        by_month[m] = (d, n + daily[d])
    ms = sorted(by_month)
    out = {}
    for k, m in enumerate(ms):
        if k + 1 < WINDOW:
            out[m] = (by_month[m][0], math.nan)
        else:
            out[m] = (by_month[m][0], float(sum(by_month[x][1] for x in ms[k + 1 - WINDOW : k + 1])))
    return out


def main(stage: str) -> None:
    OUT206.mkdir(parents=True, exist_ok=True)
    reads = readings206(monthly_listings())
    if stage == "check":
        fit = [s for d, s in reads if FIT206[0] <= d // 100 <= FIT206[1]]
        share = sum(1 for s in fit if math.isfinite(s)) / len(fit)
        up = sum(1 for s in fit if s == 1.0) / len(fit)
        res: dict[str, Any] = {"fit_months": len(fit), "share_with_reading": share, "light_share": up,
                               "passes_plan_check": share >= 0.9}  # fmt: skip
        save(OUT206 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT206 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    m0 = build("nifty")
    skip_fit = float(np.mean([not math.isfinite(s) for d, s in reads if FIT206[0] <= d // 100 <= FIT206[1]]))
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID206:
            dates, net, mk = daily(positions(m0.dates, reads, g["low"]), scale)
            ms, x = monthly(dates, net, *FIT206)
            _, xm = monthly(dates, mk, *FIT206)
            xb, beta = excess_over_market(ms, x, xm)
            s = summarise(ms, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip_fit <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip_fit, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(ms, xb, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT206 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT206 / "fit.json", {"grid": rows})
        save(OUT206 / "frozen.json", {"listings": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT206 / "frozen.json").read_text())["listings"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta = float(rule["beta"])
        xs = {}
        for scale in (1.0, 1.5, 2.0):
            dates, net, mk = daily(positions(m0.dates, reads, rule["low"]), scale)
            ms, x = monthly(dates, net, *TEST206)
            _, xm = monthly(dates, mk, *TEST206)
            xs[scale] = excess_over_market(ms, x, xm, beta)[0]
        out = {"rule": {"low": rule["low"]}, "beta": beta, **judge(ms, xs[1.0], xs[1.5], ALPHA206),
               "double_costs": summarise(ms, xs[2.0])}  # fmt: skip
        save(OUT206 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
