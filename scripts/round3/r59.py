"""Round 59: stock futures and max pain before the monthly expiry (docs/round59_plan.md), idea 123.

D trading days before each monthly stock expiry, find each share's max pain from its option open interest, buy the
near-month futures of the N shares whose max pain is furthest above (toward) or below (away) the future's close and
sell the N at the other end, closing at the expiry's close. Judged as it is.

Usage: python r59.py read | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np
import r10
from r3common import ROOT, save, summarise
from r7 import _date
from r9 import DATA9, file_for
from r10 import Ctx10, _num, contract, price, side_cost10
from r57 import max_pain

OUT59 = ROOT / "results" / "round59"
CACHE59 = DATA9 / "stockopt59.pkl"
N_TESTS59 = 123  # 122 tests in rounds 1 to 58 and the fund test, 1 idea here
ALPHA59 = 0.05 / N_TESTS59
DAYS_BEFORE = (1, 3)
DIRECTIONS = (1, -1)  # +1 toward max pain, -1 away from it
N59 = 20
MIN_SIDE = 5
MAX_MOVE = 0.20
MAX_SKIP = 0.10
NEAR = 3  # calendar days between an option's expiry and the expiry day
FIT59 = (201607, 202012)
TEST59 = (202101, 202611)
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")


def parse59(text: str, expiry: int) -> dict[str, np.ndarray]:
    """Stock options expiring within NEAR days of expiry: symbol -> rows (strike, is_call, open interest)."""
    lines = text.splitlines()
    if not lines:
        return {}
    head = lines[0]
    keep = [head] + [x for x in lines[1:] if "OPTSTK" in x or ",STO," in x]
    if "INSTRUMENT" in head:
        f = {"inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR", "typ": "OPTION_TYP",
             "oi": "OPEN_INT", "opt": "OPTSTK"}  # fmt: skip
    else:
        f = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric", "typ": "OptnTp",
             "oi": "OpnIntrst", "opt": "STO", "act": "FininstrmActlXpryDt"}  # fmt: skip
    target = r10._days(np.array([float(expiry)]))[0]
    seen: dict[int, bool] = {}
    out: dict[str, list[list[float]]] = {}
    for r in csv.DictReader(io.StringIO("\n".join(keep))):
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(f["inst"], "") != f["opt"] or g.get(f["typ"], "") not in ("CE", "PE"):
            continue
        exp = _date(g.get(f.get("act", ""), "") or g[f["exp"]])
        if exp not in seen:
            seen[exp] = abs(int(r10._days(np.array([float(exp)]))[0] - target)) <= NEAR
        if not seen[exp]:
            continue
        out.setdefault(g[f["sym"]], []).append([_num(g[f["k"]]), float(g[f["typ"]] == "CE"), _num(g[f["oi"]])])
    return {s: np.array(v, dtype=np.float64) for s, v in out.items()}


def pain_gap(opts: np.ndarray, level: float) -> float:
    """Max pain over level, less 1; NaN without MIN_SIDE strikes with open interest on each side of level."""
    if not (math.isfinite(level) and level > 0 and len(opts)):
        return math.nan
    live = np.unique(opts[opts[:, 2] > 0, 0])
    if (live > level).sum() < MIN_SIDE or (live < level).sum() < MIN_SIDE:
        return math.nan
    return max_pain(opts[:, 0], opts[:, 1], opts[:, 2]) / level - 1.0


@dataclass(frozen=True)
class Month59:
    month: int  # yyyymm of the expiry
    gap: dict[str, float]  # share -> max pain gap on the signal day
    ret: dict[str, float]  # share -> near future's return from the signal day's close to the expiry's close
    dropped: int  # shares left out for moving more than MAX_MOVE


def book59(m: Month59, direction: int, n: int, cost: float) -> tuple[float, float, float] | None:
    """(net, long side, short side) for one month; None if fewer than 4n shares have both a gap and a return."""
    cand = sorted((direction * g, s) for s, g in m.gap.items() if s in m.ret and math.isfinite(g))
    if len(cand) < 4 * n:
        return None
    cand.sort(key=lambda x: (-x[0], x[1]))
    lg = float(np.mean([m.ret[s] for _, s in cand[:n]])) - cost
    sh = -float(np.mean([m.ret[s] for _, s in cand[-n:]])) - cost
    return lg + sh, lg, sh


def run59(ms: list[Month59], direction: int, lo: int, hi: int, scale: float = 1.0) -> dict[str, Any]:
    cost = side_cost10(scale)
    months, net, lgs, shs, skipped = [], [], [], [], 0
    for m in ms:
        if not lo <= m.month <= hi:
            continue
        b = book59(m, direction, N59, cost)
        months.append(m.month)
        if b is None:
            skipped += 1
            b = (0.0, 0.0, 0.0)
        net.append(b[0])
        lgs.append(b[1])
        shs.append(b[2])
    mo = np.array(months, dtype=np.int64)
    s = summarise(mo, np.array(net))
    return {**s, "skipped": skipped, "skip_share": skipped / max(len(months), 1),
            "long": summarise(mo, np.array(lgs)), "short": summarise(mo, np.array(shs)),
            "months_up": float(np.mean(np.array(net) > 0)) if net else math.nan,
            "series": [[int(a), float(b)] for a, b in zip(mo, net, strict=True)]}  # fmt: skip


def read_opts(c: Ctx10) -> dict[int, dict[str, np.ndarray]]:
    """Day index -> stock options of the coming expiry, for each day D before an expiry."""
    if CACHE59.exists():
        out: dict[int, dict[str, np.ndarray]] = pickle.loads(CACHE59.read_bytes())  # noqa: S301 - our own cache
        return out
    out = {}
    for a, b in zip(c.expiries, c.expiries[1:], strict=False):
        for d in DAYS_BEFORE:
            i = b - d
            if i <= a:
                continue
            path = file_for(int(c.days[i]))
            assert path is not None
            with zipfile.ZipFile(path) as z:
                name = next(x for x in z.namelist() if x.lower().endswith(".csv"))
                out[i] = parse59(z.read(name).decode("utf-8", "replace"), int(c.days[b]))
    CACHE59.write_bytes(pickle.dumps(out))
    return out


def months59(c: Ctx10, opts: dict[int, dict[str, np.ndarray]], d: int) -> list[Month59]:
    out = []
    for a, b in zip(c.expiries, c.expiries[1:], strict=False):
        i = b - d
        if i <= a:
            continue
        e = int(c.days[b])
        gap, ret, dropped = {}, {}, 0
        for sym, rows in opts.get(i, {}).items():
            f0 = price(contract(c.fut[i].get(sym), e))
            f1 = price(contract(c.fut[b].get(sym), e))
            g = pain_gap(rows, f0)
            if not (math.isfinite(g) and math.isfinite(f1)):
                continue
            r = f1 / f0 - 1.0
            if abs(r) > MAX_MOVE:
                dropped += 1
                continue
            gap[sym], ret[sym] = g, r
        out.append(Month59(e // 100, gap, ret, dropped))
    return out


def main(stage: str) -> None:
    OUT59.mkdir(parents=True, exist_ok=True)
    c = r10.load10()
    opts = read_opts(c)
    if stage == "read":
        print(len(opts), "signal days")
        return
    ms = {d: months59(c, opts, d) for d in DAYS_BEFORE}
    if stage == "check":
        out: dict[str, Any] = {}
        for d, lst in ms.items():
            fit = [m for m in lst if FIT59[0] <= m.month <= FIT59[1]]
            found = [len(m.gap) for m in fit]
            short = sum(1 for x in found if x < 4 * N59)
            out[f"D{d}"] = {"fit_months": len(fit), "median_found": float(np.median(found)), "min_found": min(found),
                            "months_short": short, "dropped": sum(m.dropped for m in fit),
                            "ok": bool(np.median(found) >= 4 * N59 and short <= MAX_SKIP * len(fit))}  # fmt: skip
        out["passes_plan_check"] = all(v["ok"] for v in out.values())
        save(OUT59 / "data_check.json", out)
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT59 / "data_check.json").read_text())["passes_plan_check"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for d, di in product(DAYS_BEFORE, DIRECTIONS):
            s = run59(ms[d], di, *FIT59, scale=scale)
            ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and s["skip_share"] <= MAX_SKIP)
            rows.append({"days_before": d, "direction": "toward" if di > 0 else "away", "qualifies": ok,
                         **{k: v for k, v in s.items() if k not in ("series", "long", "short")}})  # fmt: skip
        if stage == "gross":  # the fit years with no costs, a description only
            save(OUT59 / "gross.json", [{"days_before": w["days_before"], "direction": w["direction"],
                                         "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                        for w in rows])  # fmt: skip
        else:
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            keys = ("days_before", "direction", "sharpe", "t_nw", "ann_return")
            frozen = None if best is None else {k: best[k] for k in keys}
            save(OUT59 / "fit.json", {"grid": rows})
            save(OUT59 / "frozen.json", {"max_pain_stocks": frozen})
            print("frozen", frozen)
        for w in rows:
            print(w["days_before"], w["direction"], round(w["ann_return"], 4), round(w["sharpe"], 2),
                  round(w["t_nw"], 2), w["years_up"], w["years"], w["skipped"], round(w["months_up"], 2))  # fmt: skip
    elif stage == "test":
        rule = json.loads((OUT59 / "frozen.json").read_text())["max_pain_stocks"]
        if rule is None:
            raise SystemExit("nothing frozen")
        d, di = int(rule["days_before"]), 1 if rule["direction"] == "toward" else -1
        s = run59(ms[d], di, *TEST59)
        checks: dict[str, Any] = {"double_costs": {k: run59(ms[d], di, *TEST59, scale=2.0)[k] for k in KEEP}}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = {k: run59(ms[d], di, lo, hi)[k] for k in KEEP}
        checks["long"] = {k: s["long"][k] for k in KEEP}
        checks["short"] = {k: s["short"][k] for k in KEEP}
        checks["months_up"] = s["months_up"]
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA59)
        res = {"rule": rule, **{k: v for k, v in s.items() if k not in ("long", "short")}, "bar": ALPHA59,
               "passes": passes, "checks": checks}  # fmt: skip
        save(OUT59 / "test.json", res)
        print({k: res[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
