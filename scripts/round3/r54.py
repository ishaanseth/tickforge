"""Round 54: the dividend month premium on stock futures (docs/round54_plan.md), idea 118.

Each monthly period of round 10's book, buy the stock futures of shares that went ex-dividend in the same calendar
window one year earlier (or one and two years earlier), in equal rupees, and sell Nifty futures of the same value.
Judged with no market adjustment.

Usage: python r54.py download | check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import r10
from r3common import ROOT, save, summarise
from r5common import side_costs
from r9 import DATA9
from r10 import FIT10, Ctx10, Moves, Period10

OUT54 = ROOT / "results" / "round54"
DIV54 = DATA9 / "dividends"
N_TESTS54 = 118  # 117 tests in rounds 1 to 53 and the fund test, 1 idea here
ALPHA54 = 0.05 / N_TESTS54
MIN_PAYERS = 5
MAX_SKIP = 0.10
TEST54 = (202101, 202611)
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
VARIANTS = ("last_year", "two_years")
DIV_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={now}&interval=1mo&events=div"


def parse_dividends(obj: dict[str, Any]) -> list[int] | None:
    """Ex-dividend dates (YYYYMMDD, exchange time zone) from a Yahoo chart response; None if Yahoo has no history."""
    res = (obj.get("chart") or {}).get("result") or []
    if not res:
        return None
    off = int(res[0].get("meta", {}).get("gmtoffset", 0))
    out = set()
    for e in ((res[0].get("events") or {}).get("dividends") or {}).values():
        if float(e.get("amount", 0.0)) > 0:
            d = datetime.fromtimestamp(int(e["date"]) + off, tz=timezone.utc)
            out.add(d.year * 10000 + d.month * 100 + d.day)
    return sorted(out)


def read_dividends(data_dir: Path = DIV54) -> dict[str, list[int] | None]:
    out: dict[str, list[int] | None] = {}
    for f in sorted(data_dir.glob("*.json")):
        try:
            out[f.stem] = parse_dividends(json.loads(f.read_text()))
        except (KeyError, ValueError, TypeError):
            out[f.stem] = None
    return out


def paid_in(dates: list[int], lo: int, hi: int) -> bool:
    """Any ex-dividend date in [lo, hi] (YYYYMMDD)."""
    return any(lo <= d <= hi for d in dates)


def expected(divs: dict[str, list[int] | None], lo: int, hi: int, variant: str) -> set[str]:
    """Shares expected to pay in the window [lo, hi]: paid in the same window a year earlier (and two, if asked)."""
    out = set()
    for sym, dates in divs.items():
        if dates is None:
            continue
        ok = paid_in(dates, lo - 10000, hi - 10000)
        if variant == "two_years":
            ok = ok and paid_in(dates, lo - 20000, hi - 20000)
        if ok:
            out.add(sym)
    return out


@dataclass
class Run54:
    months: np.ndarray
    net: np.ndarray  # long futures less Nifty futures, less both legs' costs
    mkt: np.ndarray
    held: np.ndarray  # shares held each period (0 when skipped)
    skipped: int


def run54(c: Ctx10, ps: list[Period10], moves: Moves, divs: dict[str, list[int] | None], variant: str) -> Run54:
    cost = r10.side_cost10(c.cost_scale) + sum(side_costs("nifty", c.cost_scale))
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        held = moves.ret.get(p.month, {})
        lo, hi = int(c.days[p.entry]), int(c.days[p.exit])
        pick = sorted(expected(divs, lo, hi, variant) & set(held))
        if len(pick) < MIN_PAYERS:
            skipped += 1
            rows.append((p.month, 0.0, mk[p.month], 0))
            continue
        lg = float(np.mean([held[s] for s in pick]))
        rows.append((p.month, lg - mk[p.month] - cost, mk[p.month], len(pick)))
    a = np.array(rows, dtype=np.float64).reshape(-1, 4)
    return Run54(a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3].astype(np.int64), skipped)


def window(r: Run54, lo: int, hi: int) -> Run54:
    k = (r.months >= lo) & (r.months <= hi)
    return Run54(r.months[k], r.net[k], r.mkt[k], r.held[k], int((r.held[k] == 0).sum()))


def symbols(c: Ctx10, ps: list[Period10]) -> list[str]:
    out: set[str] = set()
    for p in ps:
        out.update(c.fut[p.signal])
    return sorted(out)


def download(c: Ctx10, ps: list[Period10], data_dir: Path = DIV54) -> None:
    import urllib.error
    import urllib.parse
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    for sym in symbols(c, ps):
        path = data_dir / f"{sym}.json"
        if path.exists():
            continue
        url = DIV_URL.format(t=urllib.parse.quote(sym + ".NS"), now=now)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                path.write_bytes(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                path.write_text("{}")
            else:
                print(sym, e.code)
        except (urllib.error.URLError, TimeoutError) as e:
            print(sym, e)
        time.sleep(0.3)


def stats(r: Run54) -> dict[str, Any]:
    return summarise(r.months, r.net)


def main(stage: str) -> None:
    OUT54.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    if stage == "download":
        download(c, ps)
        return
    moves = r10.stock_moves(c, ps)
    divs = read_dividends()
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    if stage == "check":
        syms = symbols(c, fit_ps)
        have = [s for s in syms if divs.get(s) is not None]
        out: dict[str, Any] = {
            "futures_symbols_in_fit": len(syms),
            "with_yahoo_history": len(have),
            "share_with_history": len(have) / max(len(syms), 1),
        }
        for v in VARIANTS:
            r = run54(c, fit_ps, moves, divs, v)
            out[v] = {
                "fit_periods": len(fit_ps),
                "skipped": r.skipped,
                "skipped_share": r.skipped / max(len(fit_ps), 1),
                "can_qualify": r.skipped / max(len(fit_ps), 1) <= MAX_SKIP,
                "median_held_when_traded": float(np.median(r.held[r.held > 0])) if (r.held > 0).any() else 0.0,
            }
        save(OUT54 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if stage in ("fit", "gross"):
        cc = replace(c, cost_scale=0.0) if stage == "gross" else c
        rows = []
        for v in VARIANTS:
            r = run54(cc, fit_ps, moves, divs, v)
            s = stats(r)
            share = r.skipped / max(len(fit_ps), 1)
            ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and share <= MAX_SKIP)
            beta = float(np.cov(r.net, r.mkt)[0, 1] / np.var(r.mkt, ddof=1))
            rows.append({"variant": v, **s, "beta": beta, "skipped": r.skipped, "skipped_share": share,
                         "mean_held": float(r.held[r.held > 0].mean()) if (r.held > 0).any() else 0.0,
                         "qualifies": ok})  # fmt: skip
        if stage == "gross":  # the fit years with no costs, a description only
            save(OUT54 / "gross.json", [{"variant": w["variant"], "ann_return_before_costs": w["ann_return"],
                                         "t_nw": w["t_nw"]} for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen = None if best is None else {k: best[k] for k in ("variant", "sharpe", "t_nw", "ann_return")}
            save(OUT54 / "fit.json", {"grid": rows})
            save(OUT54 / "frozen.json", {"dividend_month": frozen})
            print("frozen", frozen)
        for w in rows:
            print(w["variant"], round(w["ann_return"], 4), round(w["t_nw"], 2), w["years_up"], w["years"], w["skipped"])
    elif stage == "test":
        rule = json.loads((OUT54 / "frozen.json").read_text())["dividend_month"]
        if rule is None:
            raise SystemExit("nothing frozen")
        test_ps = [p for p in ps if TEST54[0] <= p.month <= TEST54[1]]
        r = run54(c, test_ps, moves, divs, rule["variant"])
        s = stats(r)
        r2 = run54(replace(c, cost_scale=2.0), test_ps, moves, divs, rule["variant"])
        checks: dict[str, Any] = {"double_costs": {k: stats(r2)[k] for k in KEEP}}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: stats(window(r, lo, hi))[k] for k in KEEP}
        checks["beta"] = float(np.cov(r.net, r.mkt)[0, 1] / np.var(r.mkt, ddof=1))
        checks["mean_held"] = float(r.held[r.held > 0].mean()) if (r.held > 0).any() else 0.0
        q3 = np.isin(r.months % 100, (7, 8, 9))
        checks["jul_sep_mean_month"] = float(r.net[q3].mean()) if q3.any() else None
        checks["other_mean_month"] = float(r.net[~q3].mean()) if (~q3).any() else None
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA54)
        res = {"rule": rule, **s, "skipped": r.skipped, "bar": ALPHA54, "passes": passes, "checks": checks,
               "monthly": [[int(a), float(b)] for a, b in zip(r.months, r.net, strict=True)]}  # fmt: skip
        save(OUT54 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
