"""Round 208: timing the Nifty with implied correlation (docs/round208_plan.md), idea 298.

Each day, the correlation implied by the Nifty's at-the-money implied volatility and its 50 largest stock futures'
(by open interest value): rho = (s_I^2 - sum w^2 s^2) / ((sum w s)^2 - sum w^2 s^2). Long the Nifty near future while
rho is above its 120-day median, short below, read every H days and traded at the next close (METHOD rule 1).

Usage: python r208.py check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise
from r10 import _num
from r85 import _dt, atm_iv, parse85
from r107 import DATA107, load107

OUT208 = ROOT / "results" / "round208"
CACHE208 = DATA107 / "icorr208.pkl"
N_TESTS208 = 298  # 297 tests to round 207, 1 idea here
ALPHA208 = 0.05 / N_TESTS208
BASKET, MEDIAN_DAYS, MIN_CAL_DAYS = 50, 120, 7
FIT208 = (201701, 202012)
TEST208 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
GRID208 = [{"hold": h} for h in (5, 20)]

Day208 = tuple[float, dict[str, float]]  # (Nifty at-the-money IV, stock -> futures open interest value)


def oi_values(text: str) -> dict[str, float]:
    """Stock -> sum over its futures of open interest times close."""
    rd = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rd, [])]
    if "INSTRUMENT" in head:
        n = {"inst": "INSTRUMENT", "sym": "SYMBOL", "cl": "CLOSE", "oi": "OPEN_INT"}
        fut = "FUTSTK"
    elif "FinInstrmTp" in head:
        n = {"inst": "FinInstrmTp", "sym": "TckrSymb", "cl": "ClsPric", "oi": "OpnIntrst"}
        fut = "STF"
    else:
        return {}
    ix = {k: head.index(v) for k, v in n.items()}
    out: dict[str, float] = {}
    for r in rd:
        if len(r) <= max(ix.values()) or r[ix["inst"]].strip() != fut:
            continue
        v = _num(r[ix["cl"]]) * _num(r[ix["oi"]])
        if v > 0:
            sym = r[ix["sym"]].strip()
            out[sym] = out.get(sym, 0.0) + v
    return out


def nifty_iv(day: int, fut: dict[int, float], opt: np.ndarray) -> float:
    months = sorted(e for e in fut if (_dt(e) - _dt(day)).days >= MIN_CAL_DAYS)
    if not months:
        return math.nan
    e1 = months[0]
    return atm_iv(opt, e1, fut[e1], (_dt(e1) - _dt(day)).days / 365.0)


def _one(path: Path) -> tuple[int, Day208]:
    day = int(path.stem)
    with zipfile.ZipFile(path) as z:
        name = next(x for x in z.namelist() if x.lower().endswith(".csv"))
        text = z.read(name).decode("utf-8", "replace")
    fut, opt = parse85(text)
    return day, (nifty_iv(day, fut, opt), oi_values(text))


def read208() -> dict[int, Day208]:
    if CACHE208.exists():
        out: dict[int, Day208] = pickle.loads(CACHE208.read_bytes())  # noqa: S301 - our own cache
        return out
    with ProcessPoolExecutor(4) as ex:
        out = dict(ex.map(_one, sorted(DATA107.glob("*.zip")), chunksize=16))
    CACHE208.write_bytes(pickle.dumps(out))
    return out


def implied_corr(s_index: float, ivs: dict[str, float], size: dict[str, float], basket: int = BASKET) -> float:
    """Implied correlation from the index IV and the `basket` largest stocks (by size) that have an IV."""
    names = sorted((s for s in ivs if size.get(s, 0.0) > 0), key=lambda s: -size[s])[:basket]
    if not math.isfinite(s_index) or len(names) < basket:
        return math.nan
    w = np.array([size[s] for s in names])
    w = w / w.sum()
    s = np.array([ivs[x] for x in names])
    own = float(np.sum(w**2 * s**2))
    cross = float(np.sum(w * s)) ** 2 - own
    return (s_index**2 - own) / cross if cross > 0 else math.nan


def readings(days: list[int], book: dict[int, Day208], ivs: dict[int, dict[str, float]]) -> np.ndarray:
    out = np.full(len(days), np.nan)
    for j, d in enumerate(days):
        if d in book and d in ivs:
            out[j] = implied_corr(book[d][0], ivs[d], book[d][1])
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
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT208), r77.market_monthly(leg, *FIT208)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, net, lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    reading = np.zeros(len(sig), dtype=bool)
    reading[::hold] = True
    return (np.array(ks, dtype=np.int64), np.array([r[k] - beta * m[k] for k in ks]), np.array([r[k] for k in ks]),
            beta, r77.skipped(leg, sig, lo, hi, reading))  # fmt: skip


def main(stage: str) -> None:
    OUT208.mkdir(parents=True, exist_ok=True)
    days, _, legs = r77.load()
    leg = legs["NIFTY"]
    rho = readings(days, read208(), load107())
    sig = signal(rho)
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT208[0]) & (mo <= FIT208[1])
        band = [float(np.nanpercentile(rho[k], q)) for q in (10, 90)]
        dc: dict[str, Any] = {"share_with_reading": float(np.isfinite(sig[k]).mean()),
                              "median_rho": float(np.nanmedian(rho[k])), "rho_10_90": band}  # fmt: skip
        dc["passes_plan_check"] = bool(dc["share_with_reading"] >= MIN_DAYS)
        save(OUT208 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT208 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID208:
            m, x, _, beta, skip = run(leg, sig, g["hold"], *FIT208, scale=scale)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(skip, 3),
                  round(beta, 3))  # fmt: skip
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        frozen = None if best is None else {k: best[k] for k in ("hold", "beta", "sharpe", "t_nw", "ann_return")}
        save(OUT208 / f"{stage}.json", {"grid": rows, "frozen": frozen if stage == "fit" else None})
        if stage == "fit":
            save(OUT208 / "frozen.json", {"icorr": frozen})
        return
    if stage == "test":
        fz = json.loads((OUT208 / "frozen.json").read_text())["icorr"]
        if not fz:
            print("nothing frozen")
            return
        m, x, _, _, skip = run(leg, sig, fz["hold"], *TEST208, beta=fz["beta"])
        _, x15, _, _, _ = run(leg, sig, fz["hold"], *TEST208, scale=1.5, beta=fz["beta"])
        res = judge(m, x, x15, ALPHA208)
        res.update({"rule": fz, "skipped": skip, "monthly": r77.pairs(m, x)})
        save(OUT208 / "test.json", res)
        print({k: v for k, v in res.items() if k != "monthly"})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
