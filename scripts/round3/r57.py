"""Round 57: index futures toward max pain before expiry (docs/round57_plan.md), idea 121.

For each Nifty and Bank Nifty option expiry, D trading days before it: find the strike where option buyers' total
payout at expiry would be smallest, and buy (sell) the near-month index future if that strike is above (below) the
index by more than a threshold, closing at the expiry's close. Judged as it is.

Usage: python r57.py read | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import pickle
import sys
import zipfile
from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np
from r3common import ROOT, save, summarise
from r5common import DATA5, side_costs
from r5common import read as read_index
from r7 import _date
from r9 import DATA9
from r10 import _num

OUT57 = ROOT / "results" / "round57"
CACHE57 = DATA9 / "idx57.pkl"
N_TESTS57 = 121  # 120 tests in rounds 1 to 56 and the fund test, 1 idea here
ALPHA57 = 0.05 / N_TESTS57
SYMS = ("NIFTY", "BANKNIFTY")
INDEX_FILE = {"NIFTY": "nifty", "BANKNIFTY": "bank"}
LEG = {"NIFTY": "nifty", "BANKNIFTY": "bank"}
DAYS_BEFORE = (1, 3)
THRESHOLDS = (0.0, 0.005)
MIN_SIDE = 10
MIN_FOUND = 0.90
FIT57 = (201606, 202012)
TEST57 = (202101, 202611)
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")


@dataclass
class Day57:
    fut: dict[str, np.ndarray]  # sym -> rows (expiry, close, settle)
    opt: dict[str, np.ndarray]  # sym -> rows (expiry, strike, is_call, open interest)


def parse57(text: str) -> Day57:
    lines = text.splitlines()
    if not lines:
        return Day57({}, {})
    head = lines[0]
    keep = [head] + [x for x in lines[1:] if ",NIFTY," in x or ",BANKNIFTY," in x]
    rows = list(csv.DictReader(io.StringIO("\n".join(keep))))
    if "INSTRUMENT" in head:
        f = {"inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR", "typ": "OPTION_TYP",
             "cl": "CLOSE", "st": "SETTLE_PR", "oi": "OPEN_INT", "fut": "FUTIDX", "opt": "OPTIDX"}  # fmt: skip
    else:
        f = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric", "typ": "OptnTp",
             "cl": "ClsPric", "st": "SttlmPric", "oi": "OpnIntrst", "fut": "IDF", "opt": "IDO",
             "act": "FininstrmActlXpryDt"}  # fmt: skip
    fut: dict[str, list[list[float]]] = {}
    opt: dict[str, list[list[float]]] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        sym = g.get(f["sym"], "")
        if sym not in SYMS:
            continue
        exp = _date(g.get(f.get("act", ""), "") or g[f["exp"]])
        inst = g.get(f["inst"], "")
        if inst == f["fut"]:
            fut.setdefault(sym, []).append([float(exp), _num(g[f["cl"]]), _num(g[f["st"]])])
        elif inst == f["opt"] and g[f["typ"]] in ("CE", "PE"):
            opt.setdefault(sym, []).append([float(exp), _num(g[f["k"]]), float(g[f["typ"]] == "CE"), _num(g[f["oi"]])])
    return Day57(
        {s: np.array(sorted(v), dtype=np.float64) for s, v in fut.items()},
        {s: np.array(v, dtype=np.float64) for s, v in opt.items()},
    )


def max_pain(strike: np.ndarray, is_call: np.ndarray, oi: np.ndarray) -> float:
    """The listed strike minimising calls' OI x max(K - strike, 0) plus puts' OI x max(strike - K, 0)."""
    ks = np.unique(strike)
    c = is_call > 0
    pay = (np.maximum(ks[:, None] - strike[None, c], 0.0) * oi[None, c]).sum(axis=1)
    pay += (np.maximum(strike[None, ~c] - ks[:, None], 0.0) * oi[None, ~c]).sum(axis=1)
    return float(ks[int(np.argmin(pay))])


def enough(strike: np.ndarray, oi: np.ndarray, level: float) -> bool:
    live = np.unique(strike[oi > 0])
    return bool((live < level).sum() >= MIN_SIDE and (live > level).sum() >= MIN_SIDE)


def fut_price(rows: np.ndarray | None, expiry: int, on_expiry: bool) -> float:
    if rows is None:
        return float("nan")
    k = np.flatnonzero(rows[:, 0] == expiry)
    if not len(k):
        return float("nan")
    v = rows[k[0], 2] if on_expiry else rows[k[0], 1]
    return float(v) if v > 0 else float("nan")


@dataclass(frozen=True)
class Trade:
    sym: str
    expiry: int
    entry: int  # yyyymmdd
    pain: float
    level: float  # index close on entry
    ret: float  # near future's return from entry close to expiry close (NaN if missing)


def trades(
    days: list[int], book: dict[int, Day57], index: dict[str, dict[int, float]], sym: str, d: int
) -> list[Trade]:
    """One candidate trade per option expiry that is a file day; pain is NaN where it can't be found."""
    pos = {x: i for i, x in enumerate(days)}
    exps = sorted({int(e) for x in days for e in (book[x].opt.get(sym, np.zeros((0, 4)))[:, 0]) if int(e) in pos})
    out = []
    for e in exps:
        i = pos[e] - d
        if i < 0:
            continue
        a = days[i]
        lvl = index[sym].get(a, float("nan"))
        o = book[a].opt.get(sym)
        pain = float("nan")
        if o is not None and np.isfinite(lvl):
            m = o[:, 0] == e
            if m.any() and enough(o[m, 1], o[m, 3], lvl):
                pain = max_pain(o[m, 1], o[m, 2], o[m, 3])
        futs = book[a].fut.get(sym)
        ret = float("nan")
        if futs is not None:
            later = futs[futs[:, 0] >= e]
            if len(later):
                fe = int(later[0, 0])
                p0 = fut_price(futs, fe, False)
                p1 = fut_price(book[e].fut.get(sym), fe, fe == e)
                ret = p1 / p0 - 1.0
        out.append(Trade(sym, e, a, pain, lvl, ret))
    return out


def trade_return(t: Trade, threshold: float, scale: float = 1.0) -> float | None:
    """Net return of the trade, 0 if no position, None if it can't be priced."""
    if not (np.isfinite(t.pain) and np.isfinite(t.ret)):
        return None
    gap = t.pain / t.level - 1.0
    if abs(gap) <= threshold:
        return 0.0
    buy, sell = side_costs(LEG[t.sym], scale)
    return float(np.sign(gap) * t.ret - (buy + sell))


def monthly57(ts: dict[str, list[Trade]], threshold: float, lo: int, hi: int, scale: float = 1.0,
              only: str | None = None) -> tuple[np.ndarray, np.ndarray, int, int]:  # fmt: skip
    """(months, returns, trades taken, trades that made money): each sleeve's summed returns, averaged."""
    sleeves: dict[str, dict[int, float]] = {}
    taken = won = 0
    for sym, lst in ts.items():
        if only is not None and sym != only:
            continue
        acc: dict[int, float] = {}
        for t in lst:
            mo = t.expiry // 100
            if not lo <= mo <= hi:
                continue
            r = trade_return(t, threshold, scale)
            acc[mo] = acc.get(mo, 0.0) + (r or 0.0)
            if r:
                taken += 1
                won += r > 0
        sleeves[sym] = acc
    months = sorted(set().union(*[set(v) for v in sleeves.values()])) if sleeves else []
    x = [float(np.mean([v[m] for v in sleeves.values() if m in v])) for m in months]
    return np.array(months, dtype=np.int64), np.array(x), taken, won


class _Cache(pickle.Unpickler):
    """Our own cache; Day57 is found here even if the cache was written with r57 run as a script."""

    def find_class(self, module: str, name: str) -> Any:
        if name == "Day57":
            return Day57
        return super().find_class(module, name)


def read_all() -> tuple[list[int], dict[int, Day57]]:
    if CACHE57.exists():
        with CACHE57.open("rb") as fh:
            days, book = _Cache(fh).load()
        return days, book
    book = {}
    for path in sorted(DATA9.glob("*.zip")):
        day = int(path.stem)
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            book[day] = parse57(z.read(name).decode("utf-8", "replace"))
    days = sorted(book)
    with CACHE57.open("wb") as fh:
        pickle.dump((days, book), fh)
    return days, book


def index_closes() -> dict[str, dict[int, float]]:
    out = {}
    for sym, name in INDEX_FILE.items():
        d, _, c = read_index(name, DATA5)
        out[sym] = {int(a): float(b) for a, b in zip(d, c, strict=True)}
    return out


def main(stage: str) -> None:
    OUT57.mkdir(parents=True, exist_ok=True)
    days, book = read_all()
    if stage == "read":
        print(len(days), days[0], days[-1])
        return
    idx = index_closes()
    ts = {(sym, d): trades(days, book, idx, sym, d) for sym, d in product(SYMS, DAYS_BEFORE)}
    if stage == "check":
        out: dict[str, Any] = {}
        for (sym, d), lst in ts.items():
            fit = [t for t in lst if FIT57[0] <= t.expiry // 100 <= FIT57[1]]
            found = [t for t in fit if np.isfinite(t.pain) and np.isfinite(t.ret)]
            share = len(found) / max(len(fit), 1)
            out[f"{sym}_D{d}"] = {"expiries_in_fit": len(fit), "found": len(found), "share": share,
                                  "ok": share >= MIN_FOUND}  # fmt: skip
        out["passes_plan_check"] = all(v["ok"] for v in out.values())
        save(OUT57 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT57 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return

    def sleeves(d: int) -> dict[str, list[Trade]]:
        return {sym: ts[(sym, d)] for sym in SYMS}

    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for d, th in product(DAYS_BEFORE, THRESHOLDS):
            m, x, taken, won = monthly57(sleeves(d), th, *FIT57, scale=scale)
            s = summarise(m, x)
            ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({"days_before": d, "threshold": th, **s, "trades": taken,
                         "won_share": won / max(taken, 1), "qualifies": ok})  # fmt: skip
        if stage == "gross":  # the fit years with no costs, a description only
            save(OUT57 / "gross.json", [{"days_before": w["days_before"], "threshold": w["threshold"],
                                         "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"],
                                         "won_share": w["won_share"]} for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            keys = ("days_before", "threshold", "sharpe", "t_nw", "ann_return")
            frozen = None if best is None else {k: best[k] for k in keys}
            save(OUT57 / "fit.json", {"grid": rows})
            save(OUT57 / "frozen.json", {"max_pain": frozen})
            print("frozen", frozen)
        for w in rows:
            print(w["days_before"], w["threshold"], round(w["ann_return"], 4), round(w["sharpe"], 2),
                  round(w["t_nw"], 2), w["years_up"], w["years"], w["trades"], round(w["won_share"], 3))  # fmt: skip
    elif stage == "test":
        rule = json.loads((OUT57 / "frozen.json").read_text())["max_pain"]
        if rule is None:
            raise SystemExit("nothing frozen")
        d, th = int(rule["days_before"]), float(rule["threshold"])
        m, x, taken, won = monthly57(sleeves(d), th, *TEST57)
        s = summarise(m, x)
        checks: dict[str, Any] = {"double_costs": {k: summarise(*monthly57(sleeves(d), th, *TEST57, scale=2.0)[:2])[k]
                                                   for k in KEEP}}  # fmt: skip
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: summarise(*monthly57(sleeves(d), th, lo, hi)[:2])[k] for k in KEEP}
        for sym in SYMS:
            checks[sym] = {k: summarise(*monthly57(sleeves(d), th, *TEST57, only=sym)[:2])[k] for k in KEEP}
        checks["trades"] = taken
        checks["won_share"] = won / max(taken, 1)
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA57)
        res = {"rule": rule, **s, "bar": ALPHA57, "passes": passes, "checks": checks,
               "monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT57 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
