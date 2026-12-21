"""Round 179: daytime reversal (docs/round179_plan.md), idea 269.

Round 10's long-short stock-futures book, scored at each monthly expiry by minus the share's open-to-close returns
over the last 21 share-file days (after Lou, Polk and Skouras 2019). Higher is bought.

Usage: python r179.py check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import math
import pickle
import sys
import zipfile
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT, save
from r8 import DATA8
from r10 import Ctx10, Here, Idea10, grid

OUT179 = ROOT / "results" / "round179"
CACHE179 = ROOT / "data" / "india" / "oc179.pkl"
N_TESTS179 = 269  # 268 tests to round 178, 1 idea here
ALPHA179 = 0.05 / N_TESTS179
FIRST_CM = 20140101
WIN, MIN_VALID = 21, 15


def daytime(open_: float, close: float) -> float:
    """ln(close / open); NaN unless both positive."""
    if not (open_ > 0 and close > 0):
        return math.nan
    return math.log(close / open_)


def parse_oc(text: str) -> dict[str, float]:
    """EQ shares' daytime return, from either share-file format."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "SERIES" in keys:
        f = ("SYMBOL", "SERIES", "OPEN", "CLOSE")
    elif "SctySrs" in keys:
        f = ("TckrSymb", "SctySrs", "OpnPric", "ClsPric")
    else:
        raise ValueError("unknown bhavcopy format")
    out = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(f[1]) != "EQ":
            continue
        try:
            v = daytime(float(g[f[2]]), float(g[f[3]]))
        except ValueError:
            continue
        if math.isfinite(v):
            out[g[f[0]]] = v
    return out


def load_gaps(fno: set[str]) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Share-file days and, per F&O symbol, the day's daytime return (NaN when the share has no valid row)."""
    if CACHE179.exists():
        days, gaps = pickle.loads(CACHE179.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return days, gaps
    files = sorted(p for p in (DATA8 / "cm").glob("*.zip") if int(p.stem) >= FIRST_CM)
    days = np.array([int(p.stem) for p in files])
    out = {s: np.full(len(files), np.nan) for s in fno}
    for i, p in enumerate(files):
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            day = parse_oc(z.read(name).decode("utf-8", "replace"))
        for s, v in day.items():
            if s in out:
                out[s][i] = v
    CACHE179.parent.mkdir(parents=True, exist_ok=True)
    CACHE179.write_bytes(pickle.dumps((days, out)))
    return days, out


def window_score(x: np.ndarray) -> float:
    """x: the last WIN days' daytime returns. Their mean (the plan's scaled sum over WIN), with MIN_VALID valid."""
    ok = np.isfinite(x)
    if len(x) < WIN or ok.sum() < MIN_VALID:
        return math.nan
    return float(x[ok].mean())


def make_idea(c: Ctx10) -> Idea10:
    days, gaps = load_gaps({s for day in c.fut for s in day})

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        g = gaps.get(sym)
        if g is None:
            return math.nan
        end = int(np.searchsorted(days, int(c.days[h.t]), side="right"))
        if end < WIN:
            return math.nan
        w = window_score(g[end - WIN : end])
        return -w if math.isfinite(w) else math.nan

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT179, "daytime reversal", idea, ALPHA179, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT179 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT179 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT179, "daytime reversal", idea, ALPHA179, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
