"""Round 131: the overnight tug of war (docs/round131_plan.md), idea 221.

Round 10's long-short stock-futures book, scored at each monthly expiry by the share of the last 20 share-file days
with a positive overnight return (open over previous close) followed by a negative daytime return (close over open),
over its own average in the twelve 20-day blocks before (Akbas, Boehmer, Jiang and Koch 2022). Higher is bought.

Usage: python r131.py check | fit | gross | test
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

OUT131 = ROOT / "results" / "round131"
CACHE131 = ROOT / "data" / "india" / "oc131.pkl"
N_TESTS131 = 221  # 220 tests to round 130, 1 idea here
ALPHA131 = 0.05 / N_TESTS131
FIRST_CM = 20140101
WIN, MIN_VALID, BLOCKS, MIN_BLOCKS = 20, 15, 12, 9


def parse_oc(text: str) -> dict[str, tuple[float, float, float]]:
    """EQ shares' (open, close, previous close), from either share-file format; rows with a non-positive one dropped."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "SERIES" in keys:
        f = ("SYMBOL", "SERIES", "OPEN", "CLOSE", "PREVCLOSE")
    elif "SctySrs" in keys:
        f = ("TckrSymb", "SctySrs", "OpnPric", "ClsPric", "PrvsClsgPric")
    else:
        raise ValueError("unknown bhavcopy format")
    out = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(f[1]) != "EQ":
            continue
        try:
            o, cl, pv = float(g[f[2]]), float(g[f[3]]), float(g[f[4]])
        except ValueError:
            continue
        if o > 0 and cl > 0 and pv > 0:
            out[g[f[0]]] = (o, cl, pv)
    return out


def reversal_flags(day: dict[str, tuple[float, float, float]]) -> dict[str, bool]:
    """Per share, whether the day was a negative daytime reversal (up overnight, down in the day)."""
    return {s: (o > pv and cl < o) for s, (o, cl, pv) in day.items()}


def load_flags(fno: set[str]) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Share-file days and, per F&O symbol, 1.0 on a negative daytime reversal, 0.0 on any other valid day, NaN when
    the share has no valid row."""
    if CACHE131.exists():
        days, flags = pickle.loads(CACHE131.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return days, flags
    files = sorted(p for p in (DATA8 / "cm").glob("*.zip") if int(p.stem) >= FIRST_CM)
    days = np.array([int(p.stem) for p in files])
    out = {s: np.full(len(files), np.nan) for s in fno}
    for i, p in enumerate(files):
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            fl = reversal_flags(parse_oc(z.read(name).decode("utf-8", "replace")))
        for s, v in fl.items():
            if s in out:
                out[s][i] = 1.0 if v else 0.0
    CACHE131.parent.mkdir(parents=True, exist_ok=True)
    CACHE131.write_bytes(pickle.dumps((days, out)))
    return days, out


def abnormal_nr(x: np.ndarray) -> float:
    """x: the last (BLOCKS + 1) * WIN days' flags, oldest first. NR of the last WIN days over the mean NR of the
    blocks before; NaN when the plan's minimums are not met."""
    if len(x) < (BLOCKS + 1) * WIN:
        return math.nan
    x = x[-(BLOCKS + 1) * WIN :]
    blocks = x.reshape(BLOCKS + 1, WIN)
    valid = np.isfinite(blocks).sum(axis=1)
    nr = np.where(valid >= MIN_VALID, np.nansum(blocks, axis=1) / np.maximum(valid, 1), np.nan)
    if not math.isfinite(nr[-1]):
        return math.nan
    past = nr[:-1][np.isfinite(nr[:-1])]
    if len(past) < MIN_BLOCKS:
        return math.nan
    base = float(past.mean())
    return float(nr[-1] / base) if base > 0 else math.nan


def make_idea(c: Ctx10) -> Idea10:
    days, flags = load_flags({s for day in c.fut for s in day})

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        x = flags.get(sym)
        if x is None:
            return math.nan
        end = int(np.searchsorted(days, int(c.days[h.t]), side="right"))  # share files up to and including day t
        return abnormal_nr(x[:end])

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT131, "tug_of_war", idea, ALPHA131, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT131 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT131 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT131, "tug_of_war", idea, ALPHA131, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
