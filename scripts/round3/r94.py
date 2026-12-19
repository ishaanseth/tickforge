"""Round 94: timing the Nifty with the world's news about India (docs/round94_plan.md), ideas 178 and 179.

From GDELT 1.0's daily event files (the GDELT Project, https://www.gdeltproject.org/): each day's article-weighted
tone of events with an Indian actor (178, long when high) and the share of their articles about material conflict
(179, short when high), each against its 250-day median. The file of the calendar day before an F&O day is read on
that day, and the position starts at the next close (METHOD rule 1).

Usage: python r94.py download | check | fit | gross | test
"""

from __future__ import annotations

import io
import json
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any

import numpy as np
import r77
import r84
from pit import judge
from r3common import ROOT, save, summarise

DATA94 = ROOT / "data" / "gdelt94"
OUT94 = ROOT / "results" / "round94"
URL94 = "https://data.gdeltproject.org/events/{d}.export.CSV.zip"
FIRST_FILE = date(2013, 4, 1)
N_TESTS94 = 179  # 177 tests to round 93, 2 ideas here
ALPHA94 = 0.05 / N_TESTS94
FIT94 = (201404, 202012)
TEST94 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
IDEAS = ("tone", "conflict")
GRID94 = [{"hold": h} for h in (1, 5)]
A1, A2, QUAD, ARTICLES, TONE = 7, 17, 29, 33, 34  # columns of GDELT 1.0's event files


def aggregate(raw: bytes) -> dict[str, float]:
    """A day's totals for events whose first or second actor is Indian."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        body = z.read(z.namelist()[0])
    ev = arts = tone = conflict = 0.0
    for line in body.split(b"\n"):
        if b"\tIND" not in line:
            continue
        f = line.split(b"\t")
        if len(f) <= TONE or not (f[A1] == b"IND" or f[A2] == b"IND"):
            continue
        try:
            n, t = float(f[ARTICLES]), float(f[TONE])
        except ValueError:
            continue
        ev += 1
        arts += n
        tone += n * t
        if f[QUAD] == b"4":
            conflict += n
    return {"events": ev, "articles": arts, "tone_x_articles": tone, "conflict_articles": conflict}


def download(last: date | None = None) -> dict[str, Any]:
    DATA94.mkdir(parents=True, exist_ok=True)
    path = DATA94 / "daily.json"
    have: dict[str, Any] = json.loads(path.read_text()) if path.exists() else {}
    last = last or date(2026, 12, 18)
    days = [FIRST_FILE + timedelta(days=k) for k in range((last - FIRST_FILE).days + 1)]
    todo = [d.strftime("%Y%m%d") for d in days if d.strftime("%Y%m%d") not in have]

    def one(d: str) -> tuple[str, dict[str, float] | None]:
        url = URL94.format(d=d)  # GDELT's own file server, https only
        req = urllib.request.Request(url, headers={"User-Agent": "tickforge-research/1.0"})  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310
                return d, aggregate(resp.read())
        except Exception:  # a missing day is recorded as missing
            return d, None

    missing = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for k, (d, agg) in enumerate(pool.map(one, todo)):
            if agg is None:
                missing.append(d)
            else:
                have[d] = agg
            if k % 200 == 0:
                path.write_text(json.dumps(have))
                print("gdelt", d, file=sys.stderr)
    path.write_text(json.dumps(have))
    res = {"days": len(have), "missing": missing}
    OUT94.mkdir(parents=True, exist_ok=True)
    save(OUT94 / "download.json", res)
    return {"days": len(have), "missing": len(missing)}


def readings(days: np.ndarray) -> dict[str, np.ndarray]:
    """On each F&O day, from the file of the calendar day before."""
    have = json.loads((DATA94 / "daily.json").read_text())
    out = {i: np.full(len(days), np.nan) for i in IDEAS}
    for j, d in enumerate(days.tolist()):
        prev = (date(d // 10000, d // 100 % 100, d % 100) - timedelta(days=1)).strftime("%Y%m%d")
        a = have.get(prev)
        if not a or a["articles"] <= 0:
            continue
        out["tone"][j] = a["tone_x_articles"] / a["articles"]
        out["conflict"][j] = a["conflict_articles"] / a["articles"]
    return out


def signal(x: np.ndarray, sign: float) -> np.ndarray:
    med = r77.trailing_median(x, 250)
    s: np.ndarray = sign * np.sign(x - med)
    s[~(np.isfinite(x) & np.isfinite(med))] = np.nan
    return s


def main(stage: str) -> None:
    OUT94.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        print(download())
        return
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    rd = readings(leg.days)
    sigs = {"tone": signal(rd["tone"], 1.0), "conflict": signal(rd["conflict"], -1.0)}
    r84.FIT84 = FIT94  # round 84's runner fits beta on its own fit window; point it at this round's
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT94[0]) & (mo <= FIT94[1])
        dc: dict[str, Any] = {i: {"share_with_reading": float(np.isfinite(sigs[i][k]).mean()),
                                  "median": float(np.nanmedian(rd[i][k]))} for i in IDEAS}  # fmt: skip
        dc["passes_plan_check"] = all(v["share_with_reading"] >= MIN_DAYS for v in dc.values())
        save(OUT94 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT94 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        fit_out: dict[str, Any] = {}
        frozen: dict[str, Any] = {}
        for idea in IDEAS:
            rows = []
            for g in GRID94:
                m, x, _, beta, skip = r84.run(leg, sigs[idea], g["hold"], *FIT94, scale=scale)
                s = summarise(m, x)
                qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
                rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
                print(idea, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                      round(beta, 3))  # fmt: skip
            fit_out[idea] = rows
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen[idea] = None if best is None else {k: best[k] for k in ("hold", "beta", "sharpe", "t_nw",
                                                                           "ann_return")}  # fmt: skip
        if stage == "gross":
            save(OUT94 / "gross.json", {i: [{"hold": w["hold"], "ann_return_before_costs": w["ann_return"],
                                             "t_nw": w["t_nw"]} for w in rows]
                                        for i, rows in fit_out.items()})  # fmt: skip
            return
        save(OUT94 / "fit.json", fit_out)
        save(OUT94 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        frozen = json.loads((OUT94 / "frozen.json").read_text())
        res: dict[str, Any] = {}
        for idea, rule in frozen.items():
            if rule is None:
                res[idea] = None
                continue
            h, b = int(rule["hold"]), float(rule["beta"])
            m, x, _, _, _ = r84.run(leg, sigs[idea], h, *TEST94, beta=b)
            _, x15, _, _, _ = r84.run(leg, sigs[idea], h, *TEST94, scale=1.5, beta=b)
            v = judge(m, x, x15, ALPHA94)
            res[idea] = {"rule": rule, **v, "monthly": r77.pairs(m, x)}
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up",
                                           "years", "passes")})  # fmt: skip
        save(OUT94 / "test.json", res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
