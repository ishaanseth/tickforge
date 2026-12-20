"""Round 132: rising against falling average trade size (docs/round132_plan.md), idea 222.

Round 10's long-short stock-futures book, scored at each monthly expiry by the log of a share's average trade size
(rupees traded over number of trades) in the last 20 share-file days less its log over the 240 days before. Higher is
bought.

Usage: python r132.py check | fit | gross | test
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

OUT132 = ROOT / "results" / "round132"
CACHE132 = ROOT / "data" / "india" / "trades132.pkl"
N_TESTS132 = 222  # 221 tests to round 131, 1 idea here
ALPHA132 = 0.05 / N_TESTS132
FIRST_CM = 20140101
SHORT, LONG, MIN_SHORT, MIN_LONG = 20, 240, 15, 180


def parse_trades(text: str) -> dict[str, tuple[float, float]]:
    """EQ shares' (rupees traded, number of trades), from either share-file format, for rows with a trade."""
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    keys = {k.strip() for k in rows[0] if k is not None}
    if "SERIES" in keys:
        f = ("SYMBOL", "SERIES", "TOTTRDVAL", "TOTALTRADES")
    elif "SctySrs" in keys:
        f = ("TckrSymb", "SctySrs", "TtlTrfVal", "TtlNbOfTxsExctd")
    else:
        raise ValueError("unknown bhavcopy format")
    out = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get(f[1]) != "EQ":
            continue
        try:
            val, n = float(g[f[2]]), float(g[f[3]])
        except (ValueError, KeyError):
            continue
        if val > 0 and n > 0:
            out[g[f[0]]] = (val, n)
    return out


def load_trades(fno: set[str]) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Share-file days and, per F&O symbol, a (day, 2) array of rupees traded and trades, NaN when absent."""
    if CACHE132.exists():
        days, out = pickle.loads(CACHE132.read_bytes())  # noqa: S301 - written by this script from NSE's files
        return days, out
    files = sorted(p for p in (DATA8 / "cm").glob("*.zip") if int(p.stem) >= FIRST_CM)
    days = np.array([int(p.stem) for p in files])
    out = {s: np.full((len(files), 2), np.nan) for s in fno}
    for i, p in enumerate(files):
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            tr = parse_trades(z.read(name).decode("utf-8", "replace"))
        for s, v in tr.items():
            if s in out:
                out[s][i] = v
    CACHE132.parent.mkdir(parents=True, exist_ok=True)
    CACHE132.write_bytes(pickle.dumps((days, out)))
    return days, out


def size_change(x: np.ndarray) -> float:
    """x: (days, 2) rupees and trades, oldest first, ending at the signal day. Log average trade size over the last
    SHORT days less that over the LONG days before; NaN when the plan's minimums are not met."""
    if len(x) < SHORT + LONG:
        return math.nan
    recent, before = x[-SHORT:], x[-(SHORT + LONG) : -SHORT]
    ok_r, ok_b = np.isfinite(recent[:, 0]), np.isfinite(before[:, 0])
    if ok_r.sum() < MIN_SHORT or ok_b.sum() < MIN_LONG:
        return math.nan
    a = recent[ok_r, 0].sum() / recent[ok_r, 1].sum()
    b = before[ok_b, 0].sum() / before[ok_b, 1].sum()
    return float(math.log(a / b))


def make_idea(c: Ctx10) -> Idea10:
    days, trades = load_trades({s for day in c.fut for s in day})

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        x = trades.get(sym)
        if x is None:
            return math.nan
        end = int(np.searchsorted(days, int(c.days[h.t]), side="right"))  # share files up to and including day t
        return size_change(x[:end])

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT132, "trade_size", idea, ALPHA132, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT132 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT132 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT132, "trade_size", idea, ALPHA132, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
