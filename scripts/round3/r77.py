"""Round 77: timing Nifty and Bank Nifty futures from F&O positioning (docs/round77_plan.md), ideas 151 to 153.

151 put-call ratio against its trailing median, 152 open-interest build-up, 153 rollover with the series' direction.
Each reading from day t's file sets the near-future position held from the close of t+1 (METHOD rule 1).

Usage: python r77.py read | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import pickle
import sys
import zipfile
from dataclasses import dataclass, field
from itertools import product
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, save, summarise
from r5common import build, side_costs
from r7 import _date
from r9 import DATA9, file_for
from r10 import _num

OUT77 = ROOT / "results" / "round77"
CACHE77 = DATA9 / "idx77.pkl"
N_TESTS77 = 153  # 150 tests to round 76, 3 ideas here
ALPHA77 = 0.05 / N_TESTS77
SYMS = ("NIFTY", "BANKNIFTY")
LEG = {"NIFTY": "nifty", "BANKNIFTY": "bank"}
FIRST77 = 20100101
FIT77 = (201002, 202012)
FIT77_LONG = (201103, 202012)  # 153 needs 12 earlier expiries
TEST77 = (202101, 202611)
MIN_DAYS = 0.90
MIN_EXPIRIES = 120
MAX_SKIP = 0.10
GRIDS: dict[str, list[dict[str, Any]]] = {
    "pcr": [{"lookback": lb, "hold": h} for lb, h in product((20, 60), (1, 5))],
    "buildup": [{"threshold": th, "hold": h} for th, h in product((0.0, 0.02), (1, 5))],
    "rollover": [{"days_before": d} for d in (1, 3)],
}


@dataclass
class Day77:
    fut: dict[str, np.ndarray] = field(default_factory=dict)  # sym -> rows (expiry, close, settle, oi), by expiry
    opt: dict[str, tuple[float, float]] = field(default_factory=dict)  # sym -> (call oi, put oi), all expiries


def parse77(text: str) -> Day77:
    lines = text.splitlines()
    if not lines:
        return Day77()
    keep = [lines[0]] + [x for x in lines[1:] if ",NIFTY," in x or ",BANKNIFTY," in x]
    rows = list(csv.DictReader(io.StringIO("\n".join(keep))))
    if "INSTRUMENT" in lines[0]:
        f = {"inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "typ": "OPTION_TYP", "cl": "CLOSE",
             "st": "SETTLE_PR", "oi": "OPEN_INT", "fut": "FUTIDX", "opt": "OPTIDX"}  # fmt: skip
    else:
        f = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "typ": "OptnTp", "cl": "ClsPric",
             "st": "SttlmPric", "oi": "OpnIntrst", "fut": "IDF", "opt": "IDO",
             "act": "FininstrmActlXpryDt"}  # fmt: skip
    fut: dict[str, list[list[float]]] = {}
    calls: dict[str, float] = {}
    puts: dict[str, float] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        sym = g.get(f["sym"], "")
        if sym not in SYMS:
            continue
        inst = g.get(f["inst"], "")
        if inst == f["fut"]:
            exp = _date(g.get(f.get("act", ""), "") or g[f["exp"]])
            fut.setdefault(sym, []).append([float(exp), _num(g[f["cl"]]), _num(g[f["st"]]), _num(g[f["oi"]])])
        elif inst == f["opt"]:
            oi = _num(g[f["oi"]])
            if not np.isfinite(oi):
                continue
            if g[f["typ"]] == "CE":
                calls[sym] = calls.get(sym, 0.0) + oi
            elif g[f["typ"]] == "PE":
                puts[sym] = puts.get(sym, 0.0) + oi
    return Day77(
        {s: np.array(sorted(v), dtype=np.float64) for s, v in fut.items()},
        {s: (calls.get(s, 0.0), puts.get(s, 0.0)) for s in SYMS if s in calls or s in puts},
    )


class _Cache(pickle.Unpickler):
    def find_class(self, module: str, name: str) -> Any:
        if name == "Day77":
            return Day77
        return super().find_class(module, name)


def read_all() -> tuple[list[int], list[Day77]]:
    if CACHE77.exists():
        with CACHE77.open("rb") as fh:
            days, book = _Cache(fh).load()
        return days, book
    nifty = build("nifty")
    days, book = [], []
    for d in (int(x) for x in nifty.dates if x >= FIRST77):
        path = file_for(d)
        if path is None:
            continue
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            book.append(parse77(z.read(name).decode("utf-8", "replace")))
        days.append(d)
        if len(days) % 500 == 0:
            print("read", d, file=sys.stderr)
    with CACHE77.open("wb") as fh:
        pickle.dump((days, book), fh)
    return days, book


@dataclass
class Leg:
    """One index's daily series. Arrays are per file day i."""

    sym: str
    days: np.ndarray
    ret: np.ndarray  # return of the contract held from close i-1 to close i (NaN if it can't be priced)
    roll: np.ndarray  # day i is the held contract's expiry, so the position rolls at close i
    pcr: np.ndarray  # put oi / call oi
    oi: np.ndarray  # total futures oi
    near: np.ndarray  # expiry of the contract held from close i (0 if none)
    expiries: list[int]  # monthly futures expiries that are file days


def price(rows: np.ndarray | None, exp: float, settle: bool) -> float:
    if rows is None:
        return float("nan")
    k = np.flatnonzero(rows[:, 0] == exp)
    if not len(k):
        return float("nan")
    v = rows[k[0], 2] if settle else rows[k[0], 1]
    return float(v) if v > 0 else float("nan")


def make_leg(days: list[int], book: list[Day77], sym: str) -> Leg:
    n = len(days)
    ret = np.full(n, np.nan)
    roll = np.zeros(n, dtype=bool)
    pcr = np.full(n, np.nan)
    oi = np.full(n, np.nan)
    near = np.zeros(n)
    dayset = set(days)
    exps: set[int] = set()
    for i, (d, b) in enumerate(zip(days, book, strict=True)):
        rows = b.fut.get(sym)
        if rows is not None and len(rows):
            later = rows[rows[:, 0] > d]
            near[i] = later[0, 0] if len(later) else 0.0
            o = rows[:, 3]
            oi[i] = float(np.nansum(o)) if np.isfinite(o).any() else np.nan
            exps.update(int(e) for e in rows[:, 0] if int(e) in dayset)
        c, p = b.opt.get(sym, (0.0, 0.0))
        if c > 0 and p > 0:
            pcr[i] = p / c
        if i and near[i - 1]:
            e = near[i - 1]
            roll[i] = int(e) == d
            p0 = price(book[i - 1].fut.get(sym), e, False)
            p1 = price(rows, e, int(e) == d)
            ret[i] = p1 / p0 - 1.0
    return Leg(sym, np.array(days), ret, roll, pcr, oi, near, sorted(exps))


# ------------------------------------------------------------------ readings -> positions


def trailing_median(x: np.ndarray, lb: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for i in range(lb, len(x)):
        w = x[i - lb : i]
        w = w[np.isfinite(w)]
        if len(w) >= lb // 2:
            out[i] = np.median(w)
    return out


def signal_pcr(leg: Leg, lookback: int) -> np.ndarray:
    """+1 where the ratio is above its median of the previous `lookback` days, -1 below, NaN unknown."""
    med = trailing_median(leg.pcr, lookback)
    s: np.ndarray = np.sign(leg.pcr - med)
    s[~(np.isfinite(leg.pcr) & np.isfinite(med))] = np.nan
    return s


def signal_buildup(leg: Leg, threshold: float) -> np.ndarray:
    """Price up and oi up by more than the threshold: +1; price down and oi up: -1; otherwise 0."""
    doi = np.r_[np.nan, leg.oi[1:] / leg.oi[:-1] - 1.0]
    doi[leg.roll | np.r_[False, leg.roll[:-1]]] = np.nan  # the expiring contract's oi leaves the total around expiry
    r = leg.ret
    s = np.where(doi > threshold, np.sign(r), 0.0)
    s[~(np.isfinite(doi) & np.isfinite(r))] = np.nan
    return s


def rollover_readings(leg: Leg, book: list[Day77], days_before: int) -> list[tuple[int, float, float]]:
    """(reading day index, rollover share, the near future's change since the previous monthly expiry's close)."""
    pos = {d: i for i, d in enumerate(leg.days.tolist())}
    out = []
    prev_e: int | None = None
    for e in leg.expiries:
        i = pos[e] - days_before
        if i < 0:
            prev_e = e
            continue
        rows = book[i].fut.get(leg.sym)
        share = chg = float("nan")
        if rows is not None:
            nr = rows[rows[:, 0] == e]
            nx = rows[rows[:, 0] > e]
            if len(nr) and len(nx):
                a, b = nr[0, 3], nx[0, 3]
                if a + b > 0:
                    share = b / (a + b)
            if prev_e is not None:
                p0 = price(book[pos[prev_e]].fut.get(leg.sym), e, False)
                chg = price(rows, e, False) / p0 - 1.0
        out.append((i, share, chg))
        prev_e = e
    return out


def signal_rollover(leg: Leg, book: list[Day77], days_before: int) -> np.ndarray:
    """At each reading day: the series' direction if the share is above the median of the previous 12 readings,
    else 0; NaN on other days (the position is carried until the next reading)."""
    s = np.full(len(leg.days), np.nan)
    rd = rollover_readings(leg, book, days_before)
    shares = [x[1] for x in rd]
    for k, (i, share, chg) in enumerate(rd):
        past = [v for v in shares[max(0, k - 12) : k] if np.isfinite(v)]
        if k < 12 or len(past) < 9 or not (np.isfinite(share) and np.isfinite(chg)):
            continue
        s[i] = np.sign(chg) if share > np.median(past) else 0.0
    return s


def positions(sig: np.ndarray, hold: int, every: np.ndarray | None = None) -> np.ndarray:
    """Position held from close j. A reading on day i sets the position from close i+1 (rule 1). With hold > 1, only
    every `hold`-th day reads; `every` marks reading days instead (rollover), carried until the next one."""
    n = len(sig)
    pos = np.zeros(n)
    read = np.zeros(n, dtype=bool)
    if every is not None:
        read = every
    else:
        read[::hold] = True
    cur = 0.0
    for j in range(1, n):
        i = j - 1
        if read[i]:
            cur = 0.0 if not np.isfinite(sig[i]) else float(sig[i])
        pos[j] = cur
    return pos


def daily_net(leg: Leg, pos: np.ndarray, scale: float = 1.0) -> np.ndarray:
    """Daily net return: position held from close j-1 earns day j's return; each change, and each roll of a held
    position, pays round 5's per-side costs."""
    buy, sell = side_costs(LEG[leg.sym], scale)
    r = np.nan_to_num(leg.ret)
    prev = np.r_[0.0, pos[:-1]]
    gross: np.ndarray = prev * r
    cost = np.zeros(len(pos))
    for j in range(len(pos)):
        a, b = prev[j], pos[j]
        if leg.roll[j]:  # close the expiring contract, open the next
            cost[j] = abs(a) * (sell if a > 0 else buy) + abs(b) * (buy if b > 0 else sell)
        else:
            d = b - a
            cost[j] = d * buy if d > 0 else -d * sell
    out: np.ndarray = gross - cost
    return out


def monthly(leg: Leg, x: np.ndarray, lo: int, hi: int) -> dict[int, float]:
    mo = leg.days // 100
    out: dict[int, float] = {}
    for m in np.unique(mo).tolist():
        if lo <= m <= hi:
            out[int(m)] = float(x[mo == m].sum())
    return out


def market_monthly(leg: Leg, lo: int, hi: int) -> dict[int, float]:
    return monthly(leg, np.nan_to_num(leg.ret), lo, hi)


def skipped(leg: Leg, sig: np.ndarray, lo: int, hi: int, reading_days: np.ndarray | None = None) -> float:
    """Share of months in [lo, hi] where more than half the reading days had no reading."""
    mo = leg.days // 100
    months = [m for m in np.unique(mo).tolist() if lo <= m <= hi]
    bad = 0
    for m in months:
        k = mo == m
        if reading_days is not None:
            k = k & reading_days
            if not k.any():
                continue
        bad += int(np.isnan(sig[k]).mean() > 0.5)
    return bad / max(len(months), 1)


@dataclass
class Run:
    months: np.ndarray
    beyond: np.ndarray
    raw: np.ndarray
    betas: dict[str, float]
    skip: float


def run_setting(legs: dict[str, Leg], book: list[Day77], idea: str, cfg: dict[str, Any], lo: int, hi: int,
                scale: float = 1.0, betas: dict[str, float] | None = None, fit: tuple[int, int] = FIT77,
                only: str | None = None) -> Run:  # fmt: skip
    per: dict[str, dict[int, float]] = {}
    per_raw: dict[str, dict[int, float]] = {}
    out_b: dict[str, float] = {}
    skips = []
    for sym, leg in legs.items():
        if only is not None and sym != only:
            continue
        sig, every, hold = series(leg, book, idea, cfg)
        pos = positions(sig, hold, every)
        net = daily_net(leg, pos, scale)
        if betas is None or sym not in betas:
            fr = monthly(leg, daily_net(leg, pos, 1.0), *fit)
            fm = market_monthly(leg, *fit)
            ks = sorted(fr)
            y, x = np.array([fr[k] for k in ks]), np.array([fm[k] for k in ks])
            beta = float(np.polyfit(x, y, 1)[0])
        else:
            beta = betas[sym]
        out_b[sym] = beta
        r, m = monthly(leg, net, lo, hi), market_monthly(leg, lo, hi)
        per_raw[sym] = r
        per[sym] = {k: r[k] - beta * m[k] for k in r}
        skips.append(skipped(leg, sig, lo, hi, every))
    months = sorted(set().union(*[set(v) for v in per.values()]))
    beyond = np.array([np.mean([v[k] for v in per.values() if k in v]) for k in months])
    raw = np.array([np.mean([v[k] for v in per_raw.values() if k in v]) for k in months])
    return Run(np.array(months, dtype=np.int64), beyond, raw, out_b, float(max(skips)))


_SIG: dict[tuple[str, str, str], tuple[Leg, np.ndarray, np.ndarray | None, int]] = {}


def series(leg: Leg, book: list[Day77], idea: str, cfg: dict[str, Any]) -> tuple[np.ndarray, np.ndarray | None, int]:
    key = (leg.sym, idea, json.dumps(cfg, sort_keys=True))
    hit = _SIG.get(key)
    if hit is not None and hit[0] is leg:
        return hit[1], hit[2], hit[3]
    every = None
    hold = int(cfg.get("hold", 1))
    if idea == "pcr":
        sig = signal_pcr(leg, int(cfg["lookback"]))
    elif idea == "buildup":
        sig = signal_buildup(leg, float(cfg["threshold"]))
    else:
        sig = signal_rollover(leg, book, int(cfg["days_before"]))
        every = np.zeros(len(sig), dtype=bool)
        every[[x[0] for x in rollover_readings(leg, book, int(cfg["days_before"]))]] = True
        hold = 0
    _SIG[key] = (leg, sig, every, hold)
    return sig, every, hold


def pairs(months: np.ndarray, x: np.ndarray) -> list[list[float]]:
    return [[int(a), float(b)] for a, b in zip(months, x, strict=True)]


def fit_window(idea: str) -> tuple[int, int]:
    return FIT77_LONG if idea == "rollover" else FIT77


# ------------------------------------------------------------------ stages


def load() -> tuple[list[int], list[Day77], dict[str, Leg]]:
    days, book = read_all()
    return days, book, {s: make_leg(days, book, s) for s in SYMS}


def check(days: list[int], legs: dict[str, Leg]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    d = np.array(days)
    fit = (d // 100 >= FIT77[0]) & (d // 100 <= FIT77[1])
    for sym, leg in legs.items():
        ok = fit & np.isfinite(leg.pcr) & np.isfinite(leg.oi) & np.isfinite(leg.ret)
        n_exp = sum(1 for e in leg.expiries if FIT77[0] <= e // 100 <= FIT77[1])
        out[sym] = {"fit_days": int(fit.sum()), "with_readings": int(ok.sum()), "share": float(ok.sum() / fit.sum()),
                    "monthly_expiries": n_exp,
                    "ok": bool(ok.sum() / fit.sum() >= MIN_DAYS and n_exp >= MIN_EXPIRIES)}  # fmt: skip
    out["passes_plan_check"] = all(v["ok"] for v in out.values() if isinstance(v, dict))
    return out


def main(stage: str) -> None:
    OUT77.mkdir(parents=True, exist_ok=True)
    days, book, legs = load()
    if stage == "read":
        print(len(days), days[0], days[-1])
        return
    if stage == "check":
        dc = check(days, legs)
        save(OUT77 / "data_check.json", dc)
        print(json.dumps(dc, indent=1))
        return
    if not json.loads((OUT77 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        fit_out: dict[str, Any] = {}
        frozen: dict[str, Any] = {}
        for idea, grid in GRIDS.items():
            fw = fit_window(idea)
            rows = []
            for cfg in grid:
                run = run_setting(legs, book, idea, cfg, *fw, scale=scale, fit=fw)
                s = summarise(run.months, run.beyond)
                ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and run.skip <= MAX_SKIP)
                rows.append({**cfg, **s, "betas": run.betas, "skipped": run.skip, "qualifies": ok,
                             "raw_ann_return": summarise(run.months, run.raw)["ann_return"],
                             "monthly": pairs(run.months, run.beyond)})  # fmt: skip
                print(idea, cfg, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                      round(run.skip, 3), {k: round(v, 2) for k, v in run.betas.items()})  # fmt: skip
            fit_out[idea] = rows
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen[idea] = None if best is None else {**{k: best[k] for k in grid[0]}, "betas": best["betas"],
                                                      "sharpe": best["sharpe"], "t_nw": best["t_nw"],
                                                      "ann_return": best["ann_return"]}  # fmt: skip
        if stage == "gross":
            save(OUT77 / "gross.json", {idea: [{**{k: w[k] for k in GRIDS[idea][0]},
                                                "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                               for w in rows] for idea, rows in fit_out.items()})  # fmt: skip
        else:
            save(OUT77 / "fit.json", fit_out)
            save(OUT77 / "frozen.json", frozen)
            print("frozen", json.dumps(frozen))
    elif stage == "test":
        frozen = json.loads((OUT77 / "frozen.json").read_text())
        res: dict[str, Any] = {}
        for idea, rule in frozen.items():
            if rule is None:
                res[idea] = None
                continue
            cfg = {k: rule[k] for k in GRIDS[idea][0]}
            b = rule["betas"]
            run = run_setting(legs, book, idea, cfg, *TEST77, betas=b)
            r15 = run_setting(legs, book, idea, cfg, *TEST77, scale=1.5, betas=b)
            v = judge(run.months, run.beyond, r15.beyond, ALPHA77)
            checks: dict[str, Any] = {}
            for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
                x = run_setting(legs, book, idea, cfg, lo, hi, betas=b)
                checks[tag] = summarise(x.months, x.beyond)["ann_return"]
            for sym in SYMS:
                x = run_setting(legs, book, idea, cfg, *TEST77, betas=b, only=sym)
                checks[sym] = summarise(x.months, x.beyond)["ann_return"]
            checks["before_beta"] = summarise(run.months, run.raw)["ann_return"]
            res[idea] = {"rule": rule, **v, "split": checks,
                         "monthly": pairs(run.months, run.beyond)}  # fmt: skip
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up",
                                           "years", "passes")}, checks)  # fmt: skip
        save(OUT77 / "test.json", res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
