"""Round 274: stock futures where share lending and its fee both rose, from NSE's SLB files (docs/round274_plan.md),
idea 379.

Usage: python r274.py download | check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import sys
import time
from datetime import date, datetime
from typing import Any

import futbook
import numpy as np
import r10
import r54
from r3common import ROOT, save
from r10 import FIT10, Ctx10, Here, Idea10, Period10, calendar_spread, contract, grid, price
from scipy import stats

OUT274 = ROOT / "results" / "round274"
SLB = ROOT / "data" / "nseslb"
URL = "https://nsearchives.nseindia.com/archives/slbs/bhavcopy/SLBM_BC_{dmy}.DAT"
N_TESTS274 = 379  # 378 tests to round 273, 1 idea here
ALPHA274 = 0.05 / N_TESTS274
MIN_LENT, MAX_CORR = 40, 0.5
Loan = tuple[str, int, float, float]  # symbol, return date, shares lent, total fee


def parse_slb(text: str) -> list[Loan]:
    """Rows of one day's file. Columns: name, symbol, series, return date, type, five prices, blank, quantity, value,
    52-week high and low, trade date, trades."""
    out = []
    for line in text.splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) < 13:
            continue
        try:
            ret = int(datetime.strptime(p[3].title(), "%d-%b-%Y").strftime("%Y%m%d"))
            q, v = float(p[11]), float(p[12])
        except ValueError:
            continue
        if q > 0 and v > 0:
            out.append((p[1], ret, q, v))
    return out


def read_slb(day: int) -> list[Loan] | None:
    f = SLB / f"{day}.DAT"
    return parse_slb(f.read_text("utf-8", "replace")) if f.exists() else None


def _ord(d: int) -> int:
    return date(d // 10000, d // 100 % 100, d % 100).toordinal()


def lending(c: Ctx10) -> list[dict[str, tuple[float, float, float]] | None]:
    """For each day of the context: symbol -> (shares lent, quantity x price x years lent, total fee), summed over the
    day's return dates; None when the day has no lending file."""
    out: list[dict[str, tuple[float, float, float]] | None] = []
    for i, d in enumerate(c.days.tolist()):
        rows = read_slb(int(d))
        if rows is None:
            out.append(None)
            continue
        day: dict[str, tuple[float, float, float]] = {}
        for sym, ret, q, v in rows:
            fut = c.fut[i].get(sym)
            px = price(contract(fut, int(fut[0, 0]))) if fut is not None and len(fut) else math.nan
            left = _ord(ret) - _ord(int(d))
            if math.isfinite(px) and left > 0:
                a = day.get(sym, (0.0, 0.0, 0.0))
                day[sym] = (a[0] + q, a[1] + q * px * left / 365.0, a[2] + v)
        out.append(day)
    return out


def window_sums(
    loans: list[dict[str, tuple[float, float, float]] | None], a: int, b: int
) -> dict[str, tuple[float, float]]:
    """Days a + 1 .. b (indices): symbol -> (shares lent per file day, fee as a yearly share of the price)."""
    days = [x for x in loans[a + 1 : b + 1] if x is not None]
    tot: dict[str, tuple[float, float, float]] = {}
    for x in days:
        for s, v in x.items():
            t = tot.get(s, (0.0, 0.0, 0.0))
            tot[s] = (t[0] + v[0], t[1] + v[1], t[2] + v[2])
    return {s: (t[0] / len(days), t[2] / t[1]) for s, t in tot.items()}


def ranks(x: dict[str, float]) -> dict[str, float]:
    """Rank from the smallest (1 / n) to the largest (1), ties averaged."""
    if not x:
        return {}
    keys = sorted(x)
    r = stats.rankdata([x[k] for k in keys])
    return {k: float(v) / len(keys) for k, v in zip(keys, r, strict=True)}


def score_table(now: dict[str, tuple[float, float]], before: dict[str, tuple[float, float]]) -> dict[str, float]:
    """The plan's score: negative where quantity and fee both rose, positive where both fell, absent otherwise."""
    dq = {s: math.log(now[s][0] / before[s][0]) for s in now if s in before}
    df = {s: math.log(now[s][1] / before[s][1]) for s in dq}
    up = [s for s in dq if dq[s] > 0 and df[s] > 0]
    dn = [s for s in dq if dq[s] < 0 and df[s] < 0]
    uq, uf = ranks({s: dq[s] for s in up}), ranks({s: df[s] for s in up})
    nq, nf = ranks({s: -dq[s] for s in dn}), ranks({s: -df[s] for s in dn})
    return {s: -(uq[s] + uf[s]) / 2 for s in up} | {s: (nq[s] + nf[s]) / 2 for s in dn}


class Signal:
    """Scores for every expiry day of the context, from lending files up to that day's."""

    def __init__(self, c: Ctx10) -> None:
        loans = lending(c)
        self.have = np.array([x is not None for x in loans])
        divs = r54.read_dividends()
        self.table: dict[int, dict[str, float]] = {}
        self.lent: dict[int, int] = {}
        for x0, x1, t in zip(c.expiries, c.expiries[1:], c.expiries[2:], strict=False):
            now, before = window_sums(loans, x1, t), window_sums(loans, x0, x1)
            fno = set(c.fut[t])
            both = {s for s in now if s in before and s in fno}
            self.lent[t] = len(both)
            lo, hi = int(c.days[x0 + 1]), int(c.days[t])
            ok = {s for s in both if not r54.paid_in(divs.get(s) or [], lo, hi)}
            self.table[t] = score_table({s: now[s] for s in ok}, {s: before[s] for s in ok})

    def score(self, h: Here, sym: str, q: dict[str, Any]) -> float:
        t = self.table.get(h.t, {})
        n = int(q["n"])
        if sum(v > 0 for v in t.values()) < n or sum(v < 0 for v in t.values()) < n:
            return math.nan
        return t.get(sym, math.nan)

    def idea(self) -> Idea10:
        return Idea10(self.score, grid(n=(5, 10)), ("n",))


def download(c: Ctx10, ps: list[Period10]) -> None:
    import urllib.error
    import urllib.request

    SLB.mkdir(parents=True, exist_ok=True)
    for d in c.days.tolist():
        f = SLB / f"{int(d)}.DAT"
        if f.exists():
            continue
        url = URL.format(dmy=datetime.strptime(str(int(d)), "%Y%m%d").strftime("%d%m%Y"))
        req = urllib.request.Request(url, headers={"User-Agent": "tickforge-research/1.0"})  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                f.write_bytes(resp.read())
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                raise SystemExit(f"NSE refused {url}: stop here") from e
        time.sleep(0.2)
    r54.download(c, ps)


def machine_check(c: Ctx10, ps: list[Period10], moves: r10.Moves) -> dict[str, Any]:
    """Round 10's saved calendar-spread fit against the same fit on this machine's rebuilt caches."""
    saved = json.loads((ROOT / "results" / "round10" / "calendar_fit.json").read_text())["grid"]
    mine = r10.fit10("calendar", c, ps, moves, {})["grid"]
    rows = [{"side": a["side"], "n": a["n"], "saved": a["ann_return"], "rebuilt": b["ann_return"]}
            for a, b in zip(saved, mine, strict=True)]  # fmt: skip
    return {"rows": rows, "ok": all(abs(r["saved"] - r["rebuilt"]) <= 0.01 for r in rows)}


def data_check(c: Ctx10, ps: list[Period10], moves: r10.Moves, sig: Signal) -> dict[str, Any]:
    fit_ps = [p for p in ps if FIT10[0] <= p.month <= FIT10[1]]
    idea = sig.idea()
    lent = [sig.lent.get(p.signal, 0) for p in fit_ps]
    skipped = {}
    for q in idea.grid:
        held = moves.ret
        skipped[f"n{q['n']}"] = sum(
            r10.long_short10(r10.scores(c, p, idea, q), held.get(p.month, {}), int(q["n"])) is None for p in fit_ps
        )
    rho = []
    for p in fit_ps:
        t = sig.table.get(p.signal, {})
        carry = {s: calendar_spread(Here(c, p.signal, p.expiry), s, {"side": "low"}) for s in t}
        both = [s for s in t if math.isfinite(carry[s])]
        if len(both) >= 10:
            a, b = (stats.rankdata([m[s] for s in both]) for m in (t, carry))
            rho.append(float(np.corrcoef(a, b)[0, 1]))
    days = [i for i, d in enumerate(c.days.tolist()) if FIT10[0] * 100 <= d <= FIT10[1] * 100 + 31]
    thin = sum(n < MIN_LENT for n in lent)
    corr = float(np.mean(rho)) if rho else math.nan
    res: dict[str, Any] = {"fit_months": len(fit_ps), "share_fit_days_with_lending_file": float(sig.have[days].mean()),
           "stocks_lent_both_windows_median": float(np.median(lent)), "stocks_lent_both_windows_min": min(lent),
           "months_below_40": thin, "months_skipped": skipped, "rank_corr_with_carry": corr,
           "scored_median": float(np.median([len(sig.table.get(p.signal, {})) for p in fit_ps])),
           "machine_check": machine_check(c, ps, moves)}  # fmt: skip
    res["settings_ok"] = {k: v <= 0.10 * len(fit_ps) for k, v in skipped.items()}
    res["passes_plan_check"] = bool(
        thin < 0.5 * len(fit_ps) and abs(corr) <= MAX_CORR and any(res["settings_ok"].values())
        and res["machine_check"]["ok"]
    )  # fmt: skip
    return res


def main(stage: str) -> None:
    c = r10.load10()
    ps = r10.periods10(c)
    if stage == "download":
        download(c, ps)
        return
    OUT274.mkdir(parents=True, exist_ok=True)
    moves = r10.stock_moves(c, ps)
    sig = Signal(c)
    if stage == "check":
        res = data_check(c, ps, moves, sig)
        save(OUT274 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    dc = json.loads((OUT274 / "data_check.json").read_text())
    if dc["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    idea = sig.idea()
    idea = Idea10(idea.score, [q for q in idea.grid if dc["settings_ok"][f"n{q['n']}"]], idea.keys)
    res = futbook.run(stage, OUT274, "lending_demand", idea, ALPHA274, c, ps=ps, moves=moves)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
