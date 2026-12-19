"""Round 81: option trading against share trading, and puts against calls (docs/round81_plan.md), ideas 160 and 161.

Round 10's long-short stock-futures book from 2010, scored at each monthly expiry by the option turnover of the last
20 F&O file days: against the share's turnover (160), or puts against calls (161). The lowest are bought.

Usage: python r81.py read | check | fit | gross | test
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
import longfo
import numpy as np
import r8
import r10
import r19
from r3common import ROOT
from r9 import DATA9, file_for
from r10 import Ctx10, Here, Idea10, grid
from r66 import FIT66

OUT81 = ROOT / "results" / "round81"
CACHE81 = DATA9 / "optval81.pkl"
N_TESTS81 = 161  # 159 tests to round 80, 2 ideas here
ALPHA81 = 0.05 / N_TESTS81
WINDOW = 20
MIN_SHARE_DAYS = 15
LAKH = 100_000.0

OptValue = list[dict[str, tuple[float, float]]]  # per F&O file day: symbol -> (calls' notional, puts' notional)


def parse81(text: str) -> dict[str, tuple[float, float]]:
    """Notional rupees traded in each symbol's stock options, calls and puts, all expiries, from either format."""
    rd = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rd, [])]
    if "INSTRUMENT" in head:
        inst, opt, sym, typ, val, scale = "INSTRUMENT", "OPTSTK", "SYMBOL", "OPTION_TYP", "VAL_INLAKH", LAKH
    elif "FinInstrmTp" in head:
        inst, opt, sym, typ, val, scale = "FinInstrmTp", "STO", "TckrSymb", "OptnTp", "TtlTrfVal", 1.0
    else:
        return {}
    ki, ks, kt, kv = head.index(inst), head.index(sym), head.index(typ), head.index(val)
    out: dict[str, list[float]] = {}
    for r in rd:
        if len(r) <= max(ki, ks, kt, kv) or r[ki].strip() != opt:
            continue
        try:
            v = float(r[kv] or 0.0) * scale
        except ValueError:
            continue
        if v <= 0:
            continue
        acc = out.setdefault(r[ks].strip(), [0.0, 0.0])
        t = r[kt].strip()
        if t == "CE":
            acc[0] += v
        elif t == "PE":
            acc[1] += v
    return {s: (a[0], a[1]) for s, a in out.items()}


def option_values(c: Ctx10) -> OptValue:
    if CACHE81.exists():
        out: OptValue = pickle.loads(CACHE81.read_bytes())  # noqa: S301 - written by this script from NSE's files
        assert len(out) == len(c.days), "the option turnover cache is out of date; delete it"
        return out
    out = []
    for i, d in enumerate(c.days.tolist()):
        path = file_for(int(d))
        assert path is not None
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            out.append(parse81(z.read(name).decode("utf-8", "replace")))
        if i % 500 == 0:
            print(f"read {d}", file=sys.stderr)
    CACHE81.write_bytes(pickle.dumps(out))
    return out


def make_ideas(ov: OptValue, share_value: dict[str, np.ndarray], dates: np.ndarray) -> dict[str, Idea10]:
    def window(h: Here, sym: str) -> tuple[float, float]:
        if h.t + 1 < WINDOW:
            return math.nan, math.nan
        calls = sum(ov[i].get(sym, (0.0, 0.0))[0] for i in range(h.t + 1 - WINDOW, h.t + 1))
        puts = sum(ov[i].get(sym, (0.0, 0.0))[1] for i in range(h.t + 1 - WINDOW, h.t + 1))
        return calls, puts

    def option_share(h: Here, sym: str, q: dict[str, Any]) -> float:
        calls, puts = window(h, sym)
        sv = share_value.get(sym)
        if sv is None or not calls + puts > 0:
            return math.nan
        lo = int(np.searchsorted(dates, h.c.days[h.t + 1 - WINDOW], side="left"))
        hi = int(np.searchsorted(dates, h.c.days[h.t], side="right"))
        a = sv[lo:hi].astype(np.float64)
        ok = np.isfinite(a) & (a > 0)
        if ok.sum() < MIN_SHARE_DAYS:
            return math.nan
        return -math.log((calls + puts) / float(a[ok].sum()))

    def put_call(h: Here, sym: str, q: dict[str, Any]) -> float:
        calls, puts = window(h, sym)
        if not (calls > 0 and puts > 0):
            return math.nan
        return -math.log(puts / calls)

    return {"option_share": Idea10(option_share, grid(n=(10, 20))), "put_call": Idea10(put_call, grid(n=(10, 20)))}


def main(stage: str) -> None:
    c = longfo.load_long()
    ov = option_values(c)
    if stage == "read":
        print(len(ov), sum(len(x) for x in ov))
        return
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    value = r19.value_by_symbol(dates, fno, "value", "value81_long.pkl")
    ideas = make_ideas(ov, value, dates)
    ps = r10.periods10(c)
    moves = None if stage == "check" else r10.stock_moves(c, ps)
    for name, idea in ideas.items():
        out = OUT81 / name
        if stage == "test":
            fz = out / "frozen.json"
            if not fz.exists() or not json.loads(fz.read_text())[name]:
                print(name, "nothing frozen")
                continue
        res = futbook.run(stage, out, name, idea, ALPHA81, c, FIT66, ps, moves)
        rows = res.get("grid", [])
        print(name, json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                               {k: v for k, v in res.items() if k != "monthly"})[:2500])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
