"""Round 137: selling new stock-futures entrants (docs/round137_plan.md), idea 227.

A symbol enters when it has stock futures after none on any of the previous 60 F&O days (renames, found by ISIN, left
out). At each monthly expiry, the futures of shares that entered in the last W calendar days are sold in equal rupees
from the next close to the next expiry (round 120's event book, sold), judged beyond the market.

Usage: python r137.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import r10
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import to_date
from r8 import read_cm
from r10 import Ctx10, Moves, Period10, side_cost10

OUT137 = ROOT / "results" / "round137"
N_TESTS137 = 227  # 226 tests to round 136, 1 idea here
ALPHA137 = 0.05 / N_TESTS137
FIT137 = (201607, 202012)
TEST137 = (202101, 202611)
GAP = 60  # F&O days without futures before a symbol counts as entering
WINDOWS = (90, 180)
MIN_NAMES, MIN_PERIODS, MAX_SKIP = 3, 0.90, 0.10


def isin_on(day: int, sym: str) -> str:
    for r in read_cm(day) or []:
        if r.symbol == sym and r.isin:
            return r.isin
    return ""


def entries(present: list[set[str]], days: list[int], isin: Any = isin_on) -> list[tuple[int, str]]:
    """(yyyymmdd, symbol) of each entry, renames dropped; `isin(day, symbol)` looks up a share's ISIN."""
    last: dict[str, int] = {}
    out = []
    for i, syms in enumerate(present):
        if i >= GAP:
            new = [s for s in sorted(syms) if s not in last or i - last[s] > GAP]
            if new:
                gone = [s for s, j in last.items() if s not in syms and i - j <= GAP]
                old_isins = {isin(days[last[s]], s) for s in gone} - {""}
                for s in new:
                    if isin(days[i], s) not in old_isins:
                        out.append((days[i], s))
        for s in syms:
            last[s] = i
    return out


def flagged(ent: list[tuple[int, str]], day: int, w: int) -> list[str]:
    """Symbols that entered on a day up to and including `day` and fewer than w calendar days before it."""
    d0 = to_date(day)
    return sorted({s for d, s in ent if 0 <= (d0 - to_date(d)).days < w})


def run(c: Ctx10, ps: list[Period10], moves: Moves, ent: list[tuple[int, str]], w: int, lo: int, hi: int,
        scale: float = 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:  # fmt: skip
    cost = side_cost10(scale)
    mk = r10.market_by_period(c, ps)
    rows, skipped = [], 0
    for p in ps:
        if not lo <= p.month <= hi:
            continue
        held = moves.ret.get(p.month, {})
        names = [s for s in flagged(ent, int(c.days[p.signal]), w) if s in held]
        if len(names) < MIN_NAMES:
            skipped += 1
            rows.append((p.month, 0.0, mk[p.month]))
            continue
        rows.append((p.month, -float(np.mean([held[s] for s in names])) - cost, mk[p.month]))
    a = np.array(rows, dtype=np.float64).reshape(-1, 3)
    return a[:, 0].astype(np.int64), a[:, 1], a[:, 2], skipped


def main(stage: str) -> None:
    OUT137.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    ps = r10.periods10(c)
    days = [int(d) for d in c.days.tolist()]
    present = [{s for s, v in day.items() if len(v)} for day in c.fut]
    ent = entries(present, days)
    moves = r10.stock_moves(c, ps)
    fit_ps = [p for p in ps if FIT137[0] <= p.month <= FIT137[1]]
    if stage == "check":
        res: dict[str, Any] = {"entries": [[d, s] for d, s in ent]}
        for w in WINDOWS:
            counts = [len([s for s in flagged(ent, int(c.days[p.signal]), w) if s in moves.ret.get(p.month, {})])
                      for p in fit_ps]  # fmt: skip
            share = sum(1 for n in counts if n >= MIN_NAMES) / len(counts)
            res[f"W{w}"] = {"periods": len(counts), "median_names": float(np.median(counts)), "share_with_3": share,
                            "ok": share >= MIN_PERIODS}  # fmt: skip
        res["passes_plan_check"] = res["W180"]["ok"]
        save(OUT137 / "data_check.json", res)
        print(json.dumps({k: v for k, v in res.items() if k != "entries"}), len(ent))
        return
    dc = json.loads((OUT137 / "data_check.json").read_text())
    if not dc["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    grid = [w for w in WINDOWS if dc[f"W{w}"]["ok"]]
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for w in grid:
            m, x, mk, skipped = run(c, ps, moves, ent, w, *FIT137, scale=scale)
            xb, beta = excess_over_market(m, x, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / len(m) <= MAX_SKIP)
            rows.append({"days": w, **s, "beta": beta, "skipped": skipped, "qualifies": qual,
                         "monthly": [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]})  # fmt: skip
            print(stage, w, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped)
        if stage == "gross":
            save(OUT137 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT137 / "fit.json", {"grid": rows})
        save(OUT137 / "frozen.json", {"entrants": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT137 / "frozen.json").read_text())["entrants"]
        if rule is None:
            raise SystemExit("nothing frozen")
        w, beta = int(rule["days"]), float(rule["beta"])
        m, x, mk, skipped = run(c, ps, moves, ent, w, *TEST137)
        _, x15, _, _ = run(c, ps, moves, ent, w, *TEST137, scale=1.5)
        _, x2, _, _ = run(c, ps, moves, ent, w, *TEST137, scale=2.0)
        xb, xb15, xb2 = (excess_over_market(m, v, mk, beta)[0] for v in (x, x15, x2))
        out = {
            "rule": {"days": w},
            "beta": beta,
            **judge(m, xb, xb15, ALPHA137),
            "skipped": skipped,
            "double_costs": summarise(m, xb2),
            "monthly": [[int(a), float(b)] for a, b in zip(m, xb, strict=True)],
        }
        save(OUT137 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
