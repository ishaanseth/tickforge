"""Round 225: buying stock futures in the month their results are due (docs/round225_plan.md), idea 315.

Each share's results day in a calendar quarter is its day with the most GDELT results articles (round 144's counts),
counted with 2 or more articles. A results day d predicts a result at d + L days. At each monthly expiry the stock
futures of shares with a predicted result in the coming period are bought in equal rupees from the next close to the
next expiry, judged beyond the market. Data: the GDELT Project.

Usage: python r225.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from datetime import timedelta
from typing import Any

import numpy as np
import r10
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import to_date
from r10 import Ctx10, Moves, Period10, side_cost10

OUT225 = ROOT / "results" / "round225"
DATA225 = ROOT / "data" / "gdelt144" / "results.tsv"
DATA225T = ROOT / "data" / "gdelt225" / "results_days_test.tsv"
N_TESTS225 = 315  # 314 tests to round 224, 1 idea here
ALPHA225 = 0.05 / N_TESTS225
FIT225 = (201704, 202012)
TEST225 = (202101, 202611)
LAGS = (364, 91)
MIN_NAMES = 3
MIN_ARTICLES = 2
MIN_SHARE = 0.60

Days = dict[str, list[int]]


def quarter(d: int) -> int:
    return (d // 10000) * 10 + ((d // 100) % 100 - 1) // 3 + 1


def results_days(lines: list[str]) -> Days:
    """Symbol -> results days (yyyymmdd): per calendar quarter, the day with the most articles (earliest on a tie),
    kept only with at least MIN_ARTICLES, from round 144's `SYM<TAB>day:count:tone,...` rows."""
    out: Days = {}
    for line in lines:
        if not line.strip():
            continue
        s, rows = line.rstrip("\n").split("\t")
        best: dict[int, tuple[int, int]] = {}
        for x in rows.split(","):
            d, c, _ = x.split(":")
            day, n = int(d), int(c)
            q = quarter(day)
            if q not in best or n > best[q][1] or (n == best[q][1] and day < best[q][0]):
                best[q] = (day, n)
        out[s] = sorted(day for day, n in best.values() if n >= MIN_ARTICLES)
    return out


def read_days(lines: list[str]) -> Days:
    """The test file's `SYM<TAB>day,day,...` rows, already reduced to results days in BigQuery."""
    out: Days = {}
    for line in lines:
        if line.strip():
            s, rows = line.rstrip("\n").split("\t")
            out[s] = sorted(int(x) for x in rows.split(",") if x)
    return out


def due(days: Days, lag: int, start: int, end: int) -> list[str]:
    """Symbols with a results day d such that d + lag falls after day `start` and on or before day `end`."""
    a, b = to_date(start), to_date(end)
    out = []
    for s, ds in days.items():
        if any(a < to_date(d) + timedelta(days=lag) <= b for d in ds):
            out.append(s)
    return sorted(out)


def run(c: Ctx10, ps: list[Period10], moves: Moves, days: Days, lag: int, lo: int, hi: int,
        scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[int]]:  # fmt: skip
    """(months, book returns, market, names held each period)."""
    cost = side_cost10(scale)
    mk = r10.market_by_period(c, ps)
    rows, counts = [], []
    for p in ps:
        if not lo <= p.month <= hi:
            continue
        held = moves.ret.get(p.month, {})
        names = [s for s in due(days, lag, int(c.days[p.entry]), int(c.days[p.exit])) if s in held]
        counts.append(len(names))
        if len(names) < MIN_NAMES:
            rows.append((p.month, 0.0, mk[p.month]))
            continue
        rows.append((p.month, float(np.mean([held[s] for s in names])) - cost, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], counts


def main(stage: str) -> None:
    OUT225.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    days = results_days(DATA225.read_text().splitlines())
    if stage == "test":
        for sym, extra in read_days(DATA225T.read_text().splitlines()).items():
            qs = {quarter(d) for d in extra}  # the test file's quarters replace the fit file's partial ones
            days[sym] = sorted({d for d in days.get(sym, []) if quarter(d) not in qs} | set(extra))
    moves = r10.stock_moves(c, ps)
    if stage == "check":
        res: dict[str, Any] = {}
        for lag in LAGS:
            _, _, _, counts = run(c, ps, moves, days, lag, *FIT225)
            share = sum(1 for n in counts if n >= MIN_NAMES) / len(counts)
            res[f"L{lag}"] = {"periods": len(counts), "median_names": float(np.median(counts)), "share_with_3": share,
                              "ok": share >= MIN_SHARE}  # fmt: skip
        res["passes_plan_check"] = any(res[f"L{lag}"]["ok"] for lag in LAGS)
        save(OUT225 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT225 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [lag for lag in LAGS if dc[f"L{lag}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for lag in grid:
            m, x, mk, counts = run(c, ps, moves, days, lag, *FIT225, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            flat = sum(1 for n in counts if n < MIN_NAMES)
            rows.append({"lag": lag, **s, "beta": beta, "flat": flat, "mean_names": float(np.mean(counts)),
                         "qualifies": qual, "monthly": monthly})  # fmt: skip
            print(stage, lag, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], flat,
                  round(beta, 2))  # fmt: skip
        if stage == "gross":
            save(OUT225 / "gross.json", [{"lag": r["lag"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("lag", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT225 / "fit.json", {"grid": rows})
        save(OUT225 / "frozen.json", {"results_month": frozen})
        print("frozen", frozen)
    elif stage == "test":
        rule = json.loads((OUT225 / "frozen.json").read_text())["results_month"]
        if rule is None:
            raise SystemExit("nothing frozen")
        lag, beta = int(rule["lag"]), float(rule["beta"])
        m, x, mk, _ = run(c, ps, moves, days, lag, *TEST225)
        _, x15, _, _ = run(c, ps, moves, days, lag, *TEST225, scale=1.5)
        v = judge(m, excess_over_market(m, x, mk, beta)[0], excess_over_market(m, x15, mk, beta)[0], ALPHA225)
        monthly = [[int(a), float(b)] for a, b in zip(m, x - beta * mk, strict=True)]
        save(OUT225 / "test.json", {"rule": rule, **v, "monthly": monthly})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
