"""Round 95: US Treasury yields as a leading sign for the Nifty (docs/round95_plan.md), idea 180.

Short the Nifty near future after the US 10-year yield rose over its last 20 closes before the Indian day, long after
it fell; read every H days and traded at the next close (METHOD rule 1). Round 86's signal and runner.

Usage: python r95.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from typing import Any

import numpy as np
import r77
import r86
from pit import judge
from r3common import ROOT, save, summarise
from r5common import CHART_URL, parse_ohlc

DATA95 = ROOT / "data" / "macro95"
OUT95 = ROOT / "results" / "round95"
N_TESTS95 = 180  # 179 tests to round 94, 1 idea here
ALPHA95 = 0.05 / N_TESTS95
FIT95 = (201002, 202012)
TEST95 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
GRID95 = [{"hold": h} for h in (5, 20)]


def download() -> dict[str, str]:
    DATA95.mkdir(parents=True, exist_ok=True)
    url = CHART_URL.format(t=urllib.parse.quote("^TNX"), now=int(time.time()))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
        (DATA95 / "tnx.json").write_bytes(resp.read())
    md5 = {"tnx.json": hashlib.md5((DATA95 / "tnx.json").read_bytes()).hexdigest()}  # noqa: S324
    OUT95.mkdir(parents=True, exist_ok=True)
    save(OUT95 / "source_md5.json", md5)
    return md5


def series() -> tuple[np.ndarray, np.ndarray]:
    d, _, c = parse_ohlc(json.loads((DATA95 / "tnx.json").read_text()))
    ok = np.isfinite(c) & (c > 0)
    return d[ok], c[ok]


def main(stage: str) -> None:
    OUT95.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        print(download())
        return
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    sig = r86.signal(leg.days, *series())
    r86.FIT86 = FIT95  # round 86's runner fits beta on its own window; the same window here
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT95[0]) & (mo <= FIT95[1])
        share = float(np.isfinite(sig[k]).mean())
        dc = {"share_with_reading": share, "passes_plan_check": share >= MIN_DAYS}
        save(OUT95 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT95 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID95:
            m, x, _, beta, skip = r86.run(leg, sig, g["hold"], *FIT95, scale=scale)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT95 / "gross.json", {"yields": [{"hold": w["hold"], "ann_return_before_costs": w["ann_return"],
                                                    "t_nw": w["t_nw"]} for w in rows]})  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        keys = ("hold", "beta", "sharpe", "t_nw", "ann_return")
        save(OUT95 / "fit.json", {"yields": rows})
        save(OUT95 / "frozen.json", {"yields": None if best is None else {k: best[k] for k in keys}})
        print("frozen", best is not None)
    elif stage == "test":
        rule: Any = json.loads((OUT95 / "frozen.json").read_text())["yields"]
        if rule is None:
            raise SystemExit("nothing frozen")
        h, b = int(rule["hold"]), float(rule["beta"])
        m, x, _, _, _ = r86.run(leg, sig, h, *TEST95, beta=b)
        _, x15, _, _, _ = r86.run(leg, sig, h, *TEST95, scale=1.5, beta=b)
        v = judge(m, x, x15, ALPHA95)
        save(OUT95 / "test.json", {"yields": {"rule": rule, **v, "monthly": r77.pairs(m, x)}})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
