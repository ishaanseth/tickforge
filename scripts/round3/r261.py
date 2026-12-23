"""Round 261: four intraday setups on Nifty and Bank Nifty futures, from one-minute bars (docs/round261_plan.md),
ideas 359 to 362.

Usage: python r261.py check | fit | gross | test
"""

from __future__ import annotations

import itertools
import json
import sys
from typing import Any

import minute261
import numpy as np
import r250
import r255
from pit import judge
from r3common import ROOT, save, summarise

OUT261 = ROOT / "results" / "round261"
N_TESTS261 = 362  # 358 India tests to round 260, 4 ideas here
ALPHA261 = 0.05 / N_TESTS261
FIT261 = (201101, 202012)
TEST261 = (202101, 202302)
PAIRS = {"nifty": ("NIFTY", "NIFTY_F1", 0.0002), "bank": ("BANKNIFTY", "BANKNIFTY_F1", 0.0003)}
IDEAS = ("orb15", "vwap1000", "gap_fade", "intraday_momentum")
GAP = 0.003

Day = dict[str, np.ndarray]


def by_day(name: str) -> dict[int, Day]:
    z = minute261.load(name)
    days = z["day"]
    cut = np.r_[0, np.nonzero(np.diff(days))[0] + 1, len(days)]
    return {int(days[a]): {k: z[k][a:b] for k in ("hhmm", "o", "h", "l", "c", "v")} for a, b in itertools.pairwise(cut)}


def at(d: Day, hhmm: int) -> int | None:
    """Index of the bar ending at hhmm, or the last bar before it."""
    i = int(np.searchsorted(d["hhmm"], hhmm, side="right")) - 1
    return i if i >= 0 else None


def orb15(f: Day) -> list[tuple[float, float]]:
    """(entry, exit) per trade: positive entry for a buy, negative for a sale."""
    opening = f["hhmm"] <= 930
    if opening.sum() < 10:
        return []
    hi, lo = f["h"][opening].max(), f["l"][opening].min()
    end = at(f, 1515)
    if end is None:
        return []
    for i in np.nonzero((f["hhmm"] > 930) & (f["hhmm"] <= 1515))[0]:
        up, dn = f["h"][i] >= hi, f["l"][i] <= lo
        if up or dn:
            out = []
            if up:
                out.append((max(hi, f["o"][i]), f["c"][end]))
            if dn:
                out.append((-min(lo, f["o"][i]), f["c"][end]))
            return out
    return []


def vwap1000(f: Day) -> list[tuple[float, float]]:
    i, end = at(f, 1000), at(f, 1515)
    if i is None or end is None or f["hhmm"][i] != 1000:
        return []
    tp = (f["h"][: i + 1] + f["l"][: i + 1] + f["c"][: i + 1]) / 3.0
    v = f["v"][: i + 1]
    if v.sum() <= 0:
        return []
    vw = float((tp * v).sum() / v.sum())
    c = f["c"][i]
    if c == vw:
        return []
    return [((c if c > vw else -c), f["c"][end])]


def gap_fade(s: Day, f: Day, prev_close: float) -> list[tuple[float, float]]:
    i, j, end = at(s, 920), at(f, 920), at(f, 1515)
    if i is None or j is None or end is None or s["hhmm"][i] != 920 or f["hhmm"][j] != 920:
        return []
    g = s["c"][i] / prev_close - 1.0
    if abs(g) < GAP:
        return []
    entry = f["c"][j]
    exit_ = f["c"][end]
    for k in np.nonzero((s["hhmm"] > 920) & (s["hhmm"] <= 1515))[0]:
        if (g > 0 and s["l"][k] <= prev_close) or (g < 0 and s["h"][k] >= prev_close):
            jj = at(f, int(s["hhmm"][k]))
            if jj is not None:
                exit_ = f["c"][jj]
            break
    return [((-entry if g > 0 else entry), exit_)]


def intraday_momentum(s: Day, f: Day, prev_close: float) -> list[tuple[float, float]]:
    i, a = at(s, 945), at(f, 1500)
    if i is None or a is None or s["hhmm"][i] != 945 or f["hhmm"][a] != 1500 or a == len(f["c"]) - 1:
        return []
    r = s["c"][i] / prev_close - 1.0
    if r == 0:
        return []
    e = f["c"][a]
    return [((e if r > 0 else -e), f["c"][-1])]


def daily(pair: str, idea: str, scale: float = 1.0, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    sname, fname, slip = PAIRS[pair]
    spot, fut = by_day(sname), by_day(fname)
    rt = 0.0 if gross else r255.round_trip(slip, scale)
    days = sorted(set(spot) & set(fut))
    out_d, out_r = [], []
    prev = None
    for d in days:
        s, f = spot[d], fut[d]
        if prev is not None and len(f["c"]) >= 300 and len(s["c"]) >= 300:
            pc = float(spot[prev]["c"][-1])
            if idea == "orb15":
                tr = orb15(f)
            elif idea == "vwap1000":
                tr = vwap1000(f)
            elif idea == "gap_fade":
                tr = gap_fade(s, f, pc)
            else:
                tr = intraday_momentum(s, f, pc)
            r = sum((x / abs(e) - 1.0 if e > 0 else 1.0 - x / abs(e)) - rt for e, x in tr)
            out_d.append(d)
            out_r.append(r)
        prev = d
    return np.array(out_d), np.array(out_r)


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def main(stage: str) -> None:
    OUT261.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res: dict[str, Any] = {}
        for pair, (sname, fname, _) in PAIRS.items():
            spot, fut = by_day(sname), by_day(fname)
            yh = r255.load("nifty" if pair == "nifty" else "bank").set_index("day")["c"]
            days = [d for d in sorted(set(spot) | set(fut)) if FIT261[0] <= d // 100 <= FIT261[1]]
            full = [d for d in days if d in spot and d in fut and len(spot[d]["c"]) >= 360 and len(fut[d]["c"]) >= 360]
            near = [d for d in full if d in yh.index and abs(spot[d]["c"][-1] / yh[d] - 1.0) <= 0.005]
            yd = [d for d in yh.index if FIT261[0] <= d // 100 <= FIT261[1]]
            res[pair] = {"yahoo_days": len(yd), "full_days": len(full), "close_match": len(near),
                         "share": len(near) / max(len(yd), 1), "ok": len(near) / max(len(yd), 1) >= 0.95}  # fmt: skip
        save(OUT261 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    chk = json.loads((OUT261 / "data_check.json").read_text())
    pairs = [p for p in PAIRS if chk[p]["ok"]]
    if stage in ("fit", "gross"):
        rows = []
        for idea in IDEAS:
            for p in pairs:
                s = summarise(*r250.monthly(*daily(p, idea, gross=stage == "gross"), *FIT261))
                rows.append({"idea": idea, "index": p, **s, "qualifies": qualifies(s)})
                print(stage, idea, p, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"])
        if stage == "gross":
            save(OUT261 / "gross.json", [{"idea": q["idea"], "index": q["index"],
                                          "ann_return_before_costs": q["ann_return"], "t_nw": q["t_nw"]}
                                         for q in rows])  # fmt: skip
            return
        frozen = {}
        for idea in IDEAS:
            q = [x for x in rows if x["idea"] == idea and x["qualifies"]]
            frozen[idea] = max(q, key=lambda x: x["sharpe"])["index"] if q else None
        save(OUT261 / "fit.json", {"grid": rows})
        save(OUT261 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        frozen = json.loads((OUT261 / "frozen.json").read_text())
        out = {}
        for idea, p in frozen.items():
            if p is None:
                continue
            m, x = r250.monthly(*daily(p, idea), *TEST261)
            _, x15 = r250.monthly(*daily(p, idea, 1.5), *TEST261)
            v = judge(m, x, x15, ALPHA261)
            out[idea] = {"index": p, **v}
            print(idea, p, {z: v[z] for z in ("ann_return", "sharpe", "t_nw", "p_one_sided", "passes")})
        if not out:
            raise SystemExit("nothing frozen")
        save(OUT261 / "test.json", out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
