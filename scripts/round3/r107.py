"""Round 107: uncertainty about a share's volatility (docs/round107_plan.md), idea 194.

Round 10's long-short stock-futures book, buying the shares whose at-the-money implied volatility moved least, for its
level, over the 20 trading days before each monthly expiry and selling those whose moved most.

Usage: python r107.py check | fit | gross | test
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
from itertools import pairwise
from pathlib import Path
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT
from r5common import to_date
from r7 import _date, implied_vol
from r10 import Ctx10, Here, Idea10, grid

OUT107 = ROOT / "results" / "round107"
DATA107 = ROOT / "data" / "nsefo"
CACHE107 = DATA107 / "ivol107.pkl"
N_TESTS107 = 194  # 193 tests to round 106, 1 idea here
ALPHA107 = 0.05 / N_TESTS107
MIN_DAYS_LEFT = 7
WINDOW, MIN_VALUES = 20, 15
IV_LO, IV_HI = 0.01, 3.0


def straddle_iv(price: float, f: float, k: float, t: float) -> float:
    if not (price > abs(f - k) and f > 0 and k > 0 and t > 0):
        return math.nan
    v = implied_vol(price, f, k, t)
    return v if IV_LO <= v <= IV_HI else math.nan


def parse107(text: str, day: int) -> dict[str, float]:
    """Share -> at-the-money straddle implied volatility on the day (nearest expiry at least 7 days away)."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "INSTRUMENT" in keys:
        f = {"inst": "INSTRUMENT", "sym": "SYMBOL", "exp": "EXPIRY_DT", "k": "STRIKE_PR", "typ": "OPTION_TYP",
             "cl": "CLOSE", "n": "CONTRACTS", "opt": "OPTSTK", "fut": "FUTSTK"}  # fmt: skip
    elif "FinInstrmTp" in keys:
        f = {"inst": "FinInstrmTp", "sym": "TckrSymb", "exp": "XpryDt", "k": "StrkPric", "typ": "OptnTp",
             "cl": "ClsPric", "n": "TtlTradgVol", "opt": "STO", "fut": "STF"}  # fmt: skip
    else:
        raise ValueError("unknown bhavcopy format")
    futs: dict[str, dict[int, float]] = {}
    opts: dict[str, dict[tuple[int, float, str], float]] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        inst = g[f["inst"]]
        if inst not in (f["opt"], f["fut"]):
            continue
        try:
            cl, n = float(g[f["cl"]] or 0), float(g[f["n"]] or 0)
        except ValueError:
            continue
        sym, exp = g[f["sym"]], _date(g[f["exp"]])
        if inst == f["fut"]:
            if cl > 0:
                futs.setdefault(sym, {})[exp] = cl
        elif cl > 0 and n > 0 and g[f["typ"]] in ("CE", "PE"):
            opts.setdefault(sym, {})[(exp, float(g[f["k"]]), g[f["typ"]])] = cl
    out = {}
    d0 = to_date(day)
    for sym, book in opts.items():
        fs = futs.get(sym)
        if not fs:
            continue
        near = min((e for e in fs if e >= day), default=None)
        exps = sorted({e for e, _, _ in book if (to_date(e) - d0).days >= MIN_DAYS_LEFT})
        if near is None or not exps:
            continue
        exp, f0 = exps[0], fs[near]
        strikes = sorted({k for e, k, _ in book if e == exp})
        k = min(strikes, key=lambda x: (abs(x - f0), x))
        ce, pe = book.get((exp, k, "CE")), book.get((exp, k, "PE"))
        if ce is None or pe is None:
            continue
        fx = fs.get(exp, f0)  # the option's own month future where it trades
        v = straddle_iv(ce + pe, fx, k, (to_date(exp) - d0).days / 365.0)
        if not math.isnan(v):
            out[sym] = v
    return out


def _one(path: Path) -> tuple[int, dict[str, float]]:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return int(path.stem), parse107(z.read(name).decode("utf-8", "replace"), int(path.stem))


def load107() -> dict[int, dict[str, float]]:
    if CACHE107.exists():
        out: dict[int, dict[str, float]] = pickle.loads(CACHE107.read_bytes())  # noqa: S301 - our own cache
        return out
    with ProcessPoolExecutor(4) as ex:
        out = dict(ex.map(_one, sorted(DATA107.glob("*.zip")), chunksize=16))
    CACHE107.write_bytes(pickle.dumps(out))
    return out


def vol_of_vol(series: list[float]) -> float:
    """Std of day-to-day changes over the mean level; NaN with fewer than MIN_VALUES values."""
    vals = [v for v in series if not math.isnan(v)]
    if len(vals) < MIN_VALUES:
        return math.nan
    ch = [b - a for a, b in pairwise(series) if not (math.isnan(a) or math.isnan(b))]
    if len(ch) < MIN_VALUES - 1:
        return math.nan
    return float(np.std(ch, ddof=1) / np.mean(vals))


def make_idea(c: Ctx10, ivs: dict[int, dict[str, float]]) -> Idea10:
    days = sorted(ivs)

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        d = int(c.days[h.t])
        j = int(np.searchsorted(days, d, side="right"))
        window = days[max(0, j - WINDOW) : j]
        if len(window) < WINDOW or window[-1] != d:
            return math.nan
        return -vol_of_vol([ivs[x].get(sym, math.nan) for x in window])

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c, load107())
    if stage == "test":
        frozen = OUT107 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["volvol"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT107, "volvol", idea, ALPHA107, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
