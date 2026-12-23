"""Round 258: riding new listings after a strong first day (docs/round258_plan.md), idea 355.

Usage: python r258.py events | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from typing import Any

import numpy as np
import ohlc250
import r250
import r251
from pit import judge
from r3common import ROOT, save, summarise
from r5common import build, market, side_costs

OUT258 = ROOT / "results" / "round258"
EVENTS258 = ROOT / "data" / "india" / "listings258.json"
N_TESTS258 = 355  # 354 tests to round 257, 1 idea here
ALPHA258 = 0.05 / N_TESTS258
FIT258 = (201307, 202012)
TEST258 = (202101, 202611)
FIRST_ISIN, SEEN_UNTIL = 20130102, 20130630
GRID = (5, 20)
STAMP, STT, EXCH, SEBI, BROKER, GST, SLIP = 0.00015, 0.001, 0.0000297, 0.000001, 0.0001, 0.18, 0.001


def round_trip(scale: float = 1.0) -> float:
    fees = (EXCH + SEBI + BROKER) * (1 + GST)
    return scale * (STAMP + 2 * STT + 2 * fees + 2 * SLIP)


def rows_of(path: Any) -> list[dict[str, str]]:
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode("utf-8", "replace")
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        g = {(k or "").strip(): (v or "").strip() for k, v in r.items()}
        if "TckrSymb" in g:
            out.append({"sym": g["TckrSymb"], "series": g["SctySrs"], "isin": g["ISIN"], "o": g["OpnPric"],
                        "h": g["HghPric"], "l": g["LwPric"], "c": g["ClsPric"], "p": g["PrvsClsgPric"],
                        "v": g["TtlTrfVal"]})  # fmt: skip
        elif "ISIN" in g:
            out.append({"sym": g["SYMBOL"], "series": g["SERIES"], "isin": g["ISIN"], "o": g["OPEN"],
                        "h": g["HIGH"], "l": g["LOW"], "c": g["CLOSE"], "p": g["PREVCLOSE"],
                        "v": g["TOTTRDVAL"]})  # fmt: skip
    return out


def events() -> list[dict[str, Any]]:
    seen_isin: set[str] = set()
    seen_sym: set[str] = set()
    out = []
    for f in sorted(ohlc250.CM.glob("*.zip")):
        d = int(f.stem)
        if d < FIRST_ISIN:
            seen_sym.update(r[0] for r in [(x,) for x in ohlc250.parse(f)])
            continue
        rows = rows_of(f)
        for r in rows:
            if d > SEEN_UNTIL and r["series"] == "EQ" and r["isin"].startswith("INE") \
                    and r["isin"] not in seen_isin and r["sym"] not in seen_sym:  # fmt: skip
                try:
                    vals = {k: float(r[k]) for k in ("o", "h", "l", "c", "p", "v")}
                except ValueError:
                    vals = {}
                if vals:
                    out.append({"day": d, "sym": r["sym"], "isin": r["isin"], **vals})
        for r in rows:
            seen_isin.add(r["isin"])
            seen_sym.add(r["sym"])
    EVENTS258.write_text(json.dumps(out))
    return out


def strong(e: dict[str, Any]) -> bool:
    rng = e["h"] - e["l"]
    clv = (e["c"] - e["l"]) / rng if rng > 0 else 1.0
    return bool(e["p"] > 0 and e["c"] >= 1.10 * e["p"] and clv >= 0.75 and e["v"] >= 1e8)


def book(hold: int, scale: float = 1.0, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    dates, syms, sret = r251.share_returns()
    col = {str(s): j for j, s in enumerate(syms)}
    di = {int(d): i for i, d in enumerate(dates)}
    ev = [e for e in json.loads(EVENTS258.read_text()) if strong(e) and e["sym"] in col and e["day"] in di]
    T = len(dates)
    pnl, npos, ncost = np.zeros(T), np.zeros(T), np.zeros(T)
    for e in ev:
        j, i = col[e["sym"]], di[e["day"]]
        entry, exit_ = i + 1, i + 1 + hold
        if exit_ >= T:
            continue
        for k in range(entry + 1, exit_ + 1):
            r = sret[k, j]
            pnl[k] += r if np.isfinite(r) else 0.0
            npos[k] += 1
        ncost[entry] += 1
        ncost[exit_] += 1
    m = build("nifty")
    mk = dict(zip(m.dates.astype(int).tolist(), np.nan_to_num(market(m)).tolist(), strict=True))
    nifty = np.array([mk.get(int(d), 0.0) for d in dates])
    hb, hs = side_costs("nifty", scale)
    rt = 0.0 if gross else round_trip(scale) / 2.0
    hedge_cost = 0.0 if gross else (hb + hs) / 2.0
    held = npos > 0
    denom = np.maximum(np.maximum(npos, np.r_[npos[1:], 0.0]), 1.0)
    out = np.where(held, pnl / np.maximum(npos, 1) - nifty, 0.0) - ncost * (rt + hedge_cost) / denom
    return dates, out


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def main(stage: str) -> None:
    OUT258.mkdir(parents=True, exist_ok=True)
    if stage == "events":
        ev = events()
        print(len(ev), "listings")
        return
    ev = json.loads(EVENTS258.read_text())
    if stage == "check":
        fit = [e for e in ev if FIT258[0] <= e["day"] // 100 <= FIT258[1]]
        res = {"listings_fit": len(fit), "strong_fit": sum(strong(e) for e in fit),
               "ok": sum(strong(e) for e in fit) >= 40}  # fmt: skip
        save(OUT258 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT258 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        rows = []
        for h in GRID:
            s = summarise(*r250.monthly(*book(h, gross=stage == "gross"), *FIT258))
            rows.append({"hold": h, **s, "qualifies": qualifies(s)})
            print(stage, h, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"])
        if stage == "gross":
            save(OUT258 / "gross.json", [{"hold": q["hold"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in rows])  # fmt: skip
            return
        best = max((q for q in rows if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
        save(OUT258 / "fit.json", {"grid": rows})
        save(OUT258 / "frozen.json", {"hold": None if best is None else best["hold"]})
    elif stage == "test":
        h = json.loads((OUT258 / "frozen.json").read_text())["hold"]
        if h is None:
            raise SystemExit("nothing frozen")
        m, x = r250.monthly(*book(h), *TEST258)
        _, x15 = r250.monthly(*book(h, 1.5), *TEST258)
        v = judge(m, x, x15, ALPHA258)
        save(OUT258 / "test.json", {"hold": h, **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
