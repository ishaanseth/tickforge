"""Round 149: closes below the day's midpoint (docs/round149_plan.md), idea 239.

Round 10's long-short stock-futures book, scored at each monthly expiry by the mean over the last 21 share-file days
of ln(((high + low) / 2) / close), the steady version of Johnston's (2019) high-low midpoint gap. Higher is bought.

Usage: python r149.py check | fit | gross | test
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

OUT149 = ROOT / "results" / "round149"
CACHE149 = ROOT / "data" / "india" / "hlc149.pkl"
N_TESTS149 = 239  # 238 tests to round 148, 1 idea here
ALPHA149 = 0.05 / N_TESTS149
FIRST_CM = 20140101
WIN, MIN_VALID = 21, 15


def mid_gap(high: float, low: float, close: float) -> float:
    """ln(((high + low) / 2) / close); NaN unless all positive with high >= close >= low."""
    if not (low > 0 and high >= close >= low):
        return math.nan
    return math.log((high + low) / 2 / close)


def parse_hlc(text: str) -> dict[str, float]:
    """EQ shares' midpoint gap, from either share-file format."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "SERIES" in keys:
        f = ("SYMBOL", "SERIES", "HIGH", "LOW", "CLOSE")
    elif "SctySrs" in keys:
        f = ("TckrSymb", "SctySrs", "HghPric", "LwPric", "ClsPric")
    else:
        raise ValueError("unknown bhavcopy format")
    out = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(f[1]) != "EQ":
            continue
        try:
            v = mid_gap(float(g[f[2]]), float(g[f[3]]), float(g[f[4]]))
        except ValueError:
            continue
        if math.isfinite(v):
            out[g[f[0]]] = v
    return out


def load_gaps(fno: set[str]) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Share-file days and, per F&O symbol, the day's midpoint gap (NaN when the share has no valid row)."""
    if CACHE149.exists():
        days, gaps = pickle.loads(CACHE149.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return days, gaps
    files = sorted(p for p in (DATA8 / "cm").glob("*.zip") if int(p.stem) >= FIRST_CM)
    days = np.array([int(p.stem) for p in files])
    out = {s: np.full(len(files), np.nan) for s in fno}
    for i, p in enumerate(files):
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            day = parse_hlc(z.read(name).decode("utf-8", "replace"))
        for s, v in day.items():
            if s in out:
                out[s][i] = v
    CACHE149.parent.mkdir(parents=True, exist_ok=True)
    CACHE149.write_bytes(pickle.dumps((days, out)))
    return days, out


def window_score(x: np.ndarray) -> float:
    """x: the last WIN days' gaps. Their mean, with at least MIN_VALID valid days."""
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
        return window_score(g[end - WIN : end])

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT149, "midpoint gap", idea, ALPHA149, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT149 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT149 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT149, "midpoint gap", idea, ALPHA149, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
