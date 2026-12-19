"""Round 85: timing the Nifty with its option smile (docs/round85_plan.md), ideas 166 and 167.

From each day's F&O file: the front monthly put's implied volatility near 95% of the forward less at-the-money (166),
and front less back at-the-money implied volatility (167). Long the Nifty near future above the 250-day median,
short below, traded at the next close (METHOD rule 1).

Usage: python r85.py read | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from datetime import date
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise
from r7 import _date
from r9 import DATA9, file_for
from r10 import _num, iv_one

OUT85 = ROOT / "results" / "round85"
CACHE85 = DATA9 / "niftyopt85.pkl"
N_TESTS85 = 167  # 165 tests to round 84, 2 ideas here
ALPHA85 = 0.05 / N_TESTS85
MIN_CAL_DAYS = 7
MEDIAN_DAYS = 250
FIT85 = (201102, 202012)
TEST85 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
IDEAS = ("skew", "term")
GRID85 = [{"hold": h} for h in (5, 20)]

Day85 = tuple[dict[int, float], np.ndarray]  # (future expiry -> close, option rows: expiry, strike, is_call, close)


def parse85(text: str) -> Day85:
    lines = text.splitlines()
    if not lines:
        return {}, np.zeros((0, 4))
    keep = [lines[0]] + [x for x in lines[1:] if ",NIFTY," in x]
    rd = csv.reader(io.StringIO("\n".join(keep)))
    head = [h.strip() for h in next(rd)]
    if "INSTRUMENT" in head:
        n = {"inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR", "typ": "OPTION_TYP",
             "cl": "CLOSE", "vol": "CONTRACTS", "fut": "FUTIDX", "opt": "OPTIDX"}  # fmt: skip
    else:
        n = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "FininstrmActlXpryDt", "k": "StrkPric", "typ": "OptnTp",
             "cl": "ClsPric", "vol": "TtlTradgVol", "fut": "IDF", "opt": "IDO"}  # fmt: skip
        if n["exp"] not in head:
            n["exp"] = "XpryDt"
    ix = {k: head.index(v) for k, v in n.items() if k not in ("fut", "opt")}
    fut: dict[int, float] = {}
    opt: list[list[float]] = []
    for r in rd:
        if len(r) <= max(ix.values()) or r[ix["sym"]].strip() != "NIFTY":
            continue
        inst = r[ix["inst"]].strip()
        exp = _date(r[ix["exp"]].strip())
        cl = _num(r[ix["cl"]])
        if inst == n["fut"] and cl > 0:
            fut[exp] = cl
        elif inst == n["opt"] and cl > 0 and _num(r[ix["vol"]]) > 0:
            t = r[ix["typ"]].strip()
            if t in ("CE", "PE"):
                opt.append([float(exp), _num(r[ix["k"]]), float(t == "CE"), cl])
    return fut, np.array(opt, dtype=np.float64).reshape(-1, 4)


def read_all(days: list[int]) -> list[Day85]:
    if CACHE85.exists():
        out: list[Day85] = pickle.loads(CACHE85.read_bytes())  # noqa: S301 - written by this script
        assert len(out) == len(days), "the Nifty option cache is out of date; delete it"
        return out
    out = []
    for i, d in enumerate(days):
        path = file_for(d)
        assert path is not None
        with zipfile.ZipFile(path) as z:
            name = next(x for x in z.namelist() if x.lower().endswith(".csv"))
            out.append(parse85(z.read(name).decode("utf-8", "replace")))
        if i % 500 == 0:
            print("read", d, file=sys.stderr)
    CACHE85.write_bytes(pickle.dumps(out))
    return out


def _dt(d: int) -> date:
    return date(d // 10000, d // 100 % 100, d % 100)


def atm_iv(opt: np.ndarray, exp: int, f: float, t: float) -> float:
    """Average of call and put implied volatility at the traded strike nearest the forward that has both."""
    m = opt[opt[:, 0] == exp]
    calls = {k: px for _, k, c, px in m if c > 0}
    puts = {k: px for _, k, c, px in m if c == 0}
    both = sorted(set(calls) & set(puts), key=lambda k: (abs(k / f - 1.0), k))
    if not both or abs(both[0] / f - 1.0) > 0.03:
        return math.nan
    k = both[0]
    a, b = iv_one(calls[k], f, k, t, True), iv_one(puts[k], f, k, t, False)
    return 0.5 * (a + b) if math.isfinite(a) and math.isfinite(b) else math.nan


def put_iv(opt: np.ndarray, exp: int, f: float, t: float, target: float = 0.95) -> float:
    m = opt[(opt[:, 0] == exp) & (opt[:, 2] == 0)]
    if not len(m):
        return math.nan
    j = int(np.argmin(np.abs(m[:, 1] / f - target)))
    if abs(m[j, 1] / f - target) > 0.02:
        return math.nan
    return iv_one(m[j, 3], f, m[j, 1], t, False)


def readings(days: list[int], book: list[Day85]) -> dict[str, np.ndarray]:
    out = {i: np.full(len(days), np.nan) for i in IDEAS}
    for j, (d, (fut, opt)) in enumerate(zip(days, book, strict=True)):
        months = sorted(e for e in fut if (_dt(e) - _dt(d)).days >= MIN_CAL_DAYS)
        if not months:
            continue
        e1 = months[0]
        t1 = (_dt(e1) - _dt(d)).days / 365.0
        a1 = atm_iv(opt, e1, fut[e1], t1)
        out["skew"][j] = put_iv(opt, e1, fut[e1], t1) - a1
        if len(months) > 1:
            e2 = months[1]
            out["term"][j] = a1 - atm_iv(opt, e2, fut[e2], (_dt(e2) - _dt(d)).days / 365.0)
    return out


def signal(x: np.ndarray) -> np.ndarray:
    med = r77.trailing_median(x, MEDIAN_DAYS)
    s: np.ndarray = np.sign(x - med)
    s[~(np.isfinite(x) & np.isfinite(med))] = np.nan
    return s


def run(leg: r77.Leg, sig: np.ndarray, hold: int, lo: int, hi: int, scale: float = 1.0,
        beta: float | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:  # fmt: skip
    pos = r77.positions(sig, hold)
    net = r77.daily_net(leg, pos, scale)
    if beta is None:
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT85), r77.market_monthly(leg, *FIT85)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, net, lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    reading = np.zeros(len(sig), dtype=bool)
    reading[::hold] = True
    return (np.array(ks, dtype=np.int64), np.array([r[k] - beta * m[k] for k in ks]), np.array([r[k] for k in ks]),
            beta, r77.skipped(leg, sig, lo, hi, reading))  # fmt: skip


def main(stage: str) -> None:
    OUT85.mkdir(parents=True, exist_ok=True)
    days, _, legs = r77.load()
    leg = legs["NIFTY"]
    book = read_all(days)
    if stage == "read":
        print(len(book))
        return
    rd = readings(days, book)
    sigs = {i: signal(rd[i]) for i in IDEAS}
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT85[0]) & (mo <= FIT85[1])
        dc: dict[str, Any] = {i: {"share_with_reading": float(np.isfinite(rd[i][k]).mean()),
                                  "median_reading": float(np.nanmedian(rd[i][k]))} for i in IDEAS}  # fmt: skip
        dc["passes_plan_check"] = all(v["share_with_reading"] >= MIN_DAYS for v in dc.values())
        save(OUT85 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT85 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        fit_out: dict[str, Any] = {}
        frozen: dict[str, Any] = {}
        for idea in IDEAS:
            rows = []
            for g in GRID85:
                m, x, _, beta, skip = run(leg, sigs[idea], g["hold"], *FIT85, scale=scale)
                s = summarise(m, x)
                qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
                rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
                print(idea, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                      round(skip, 3), round(beta, 3))  # fmt: skip
            fit_out[idea] = rows
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen[idea] = None if best is None else {k: best[k] for k in ("hold", "beta", "sharpe", "t_nw",
                                                                           "ann_return")}  # fmt: skip
        if stage == "gross":
            save(OUT85 / "gross.json", {i: [{"hold": w["hold"], "ann_return_before_costs": w["ann_return"],
                                             "t_nw": w["t_nw"]} for w in rows]
                                        for i, rows in fit_out.items()})  # fmt: skip
            return
        save(OUT85 / "fit.json", fit_out)
        save(OUT85 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        frozen = json.loads((OUT85 / "frozen.json").read_text())
        res: dict[str, Any] = {}
        for idea, rule in frozen.items():
            if rule is None:
                res[idea] = None
                continue
            h, b = int(rule["hold"]), float(rule["beta"])
            m, x, raw, _, _ = run(leg, sigs[idea], h, *TEST85, beta=b)
            _, x15, _, _, _ = run(leg, sigs[idea], h, *TEST85, scale=1.5, beta=b)
            v = judge(m, x, x15, ALPHA85)
            res[idea] = {"rule": rule, **v, "split": {"before_beta": summarise(m, raw)["ann_return"]},
                         "monthly": r77.pairs(m, x)}  # fmt: skip
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years",
                                           "passes")})  # fmt: skip
        save(OUT85 / "test.json", res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
