"""Round 136: call against put open-interest growth in stock options (docs/round136_plan.md), idea 226.

Round 10's long-short stock-futures book, scored at each monthly expiry t by the 5-day growth of call open interest
less that of put open interest in the stock's options expiring after t (Fodor, Krieger and Doran 2011). Higher is
bought.

Usage: python r136.py parse | check | fit | gross | test
"""

from __future__ import annotations

import io
import json
import math
import pickle
import sys
import zipfile
from multiprocessing import Pool
from pathlib import Path
from typing import Any

import futbook
import numpy as np
import pandas as pd
import r10
from r3common import ROOT, save
from r10 import Ctx10, Here, Idea10, grid

OUT136 = ROOT / "results" / "round136"
DATAFO = ROOT / "data" / "nsefo"
CACHE136 = DATAFO / "optoi136.pkl"
N_TESTS136 = 226  # 225 tests to round 135, 1 idea here
ALPHA136 = 0.05 / N_TESTS136
LAG = 5

OI = dict[str, dict[tuple[int, bool], float]]  # symbol -> (expiry, is call) -> open interest


def parse_oi(text: str) -> OI:
    """Stock options' open interest summed by symbol, expiry and call or put, from either F&O file format."""
    df = pd.read_csv(io.StringIO(text), dtype=str)
    df.columns = [c.strip() for c in df.columns]
    if "INSTRUMENT" in df.columns:
        df = df[df["INSTRUMENT"].str.strip() == "OPTSTK"]
        exp = pd.to_datetime(df["EXPIRY_DT"].str.strip(), format="%d-%b-%Y")
        sym, typ, oi = df["SYMBOL"].str.strip(), df["OPTION_TYP"].str.strip(), df["OPEN_INT"]
    elif "FinInstrmTp" in df.columns:
        df = df[df["FinInstrmTp"].str.strip() == "STO"]
        col = "FininstrmActlXpryDt" if df["FininstrmActlXpryDt"].notna().all() else "XpryDt"
        exp = pd.to_datetime(df[col].str.strip(), format="%Y-%m-%d")
        sym, typ, oi = df["TckrSymb"].str.strip(), df["OptnTp"].str.strip(), df["OpnIntrst"]
    else:
        raise ValueError("unknown bhavcopy format")
    g = pd.DataFrame({"s": sym.values, "e": (exp.dt.year * 10000 + exp.dt.month * 100 + exp.dt.day).values,
                      "c": (typ == "CE").values, "oi": pd.to_numeric(oi, errors="coerce").fillna(0).values})  # fmt: skip
    g = g[typ.isin(["CE", "PE"]).values].groupby(["s", "e", "c"])["oi"].sum()
    out: OI = {}
    for (s, e, c), v in g.items():
        out.setdefault(str(s), {})[(int(e), bool(c))] = float(v)
    return out


def _read(path: Path) -> tuple[int, OI]:
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return int(path.stem), parse_oi(z.read(name).decode("utf-8", "replace"))


def load_oi() -> dict[int, OI]:
    if CACHE136.exists():
        out: dict[int, OI] = pickle.loads(CACHE136.read_bytes())  # noqa: S301 - written by this script
        return out
    files = sorted(DATAFO.glob("2*.zip"))
    with Pool(4) as pool:
        out = dict(pool.map(_read, files, chunksize=16))
    CACHE136.write_bytes(pickle.dumps(out))
    return out


def oi_growth(now: dict[tuple[int, bool], float], before: dict[tuple[int, bool], float], after: int) -> float:
    """log call growth less log put growth, counting only options expiring after `after`; NaN if any total is 0."""
    def tot(d: dict[tuple[int, bool], float], call: bool) -> float:
        return sum(v for (e, c), v in d.items() if c == call and e > after)

    c1, c0, p1, p0 = tot(now, True), tot(before, True), tot(now, False), tot(before, False)
    if min(c1, c0, p1, p0) <= 0:
        return math.nan
    return math.log(c1 / c0) - math.log(p1 / p0)


def make_idea(c: Ctx10) -> Idea10:
    oi = load_oi()

    def score(h: Here, sym: str, q: dict[str, Any]) -> float:
        if h.t < LAG:
            return math.nan
        d1, d0 = int(c.days[h.t]), int(c.days[h.t - LAG])
        now, before = oi.get(d1, {}).get(sym), oi.get(d0, {}).get(sym)
        if now is None or before is None:
            return math.nan
        return oi_growth(now, before, d1)

    return Idea10(score, grid(n=(10, 20)))


def main(stage: str) -> None:
    if stage == "parse":
        print(len(load_oi()))
        return
    c = r10.load10()
    idea = make_idea(c)
    if stage == "check":
        res = futbook.run("check", OUT136, "oi_growth", idea, ALPHA136, c)
        res["passes_plan_check"] = bool(res["periods_below_4n"] <= 0.1 * res["fit_periods"])
        save(OUT136 / "data_check.json", res)
        print(json.dumps(res))
        return
    if json.loads((OUT136 / "data_check.json").read_text())["passes_plan_check"] is not True:
        raise SystemExit("the data check failed, so nothing is fitted")
    res = futbook.run(stage, OUT136, "oi_growth", idea, ALPHA136, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
