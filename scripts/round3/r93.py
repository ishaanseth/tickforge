"""Round 93: following foreign investors' monthly flows (docs/round93_plan.md), idea 177.

NSDL's monthly net equity investment by FPIs. Long the Nifty near future while the latest complete month's flow is
high (above zero, or above its 12-month median), short otherwise; each month's figure is used from the third F&O day
of the next month and traded at the next close (METHOD rule 1).

Usage: python r93.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise

DATA93 = ROOT / "data" / "nsdl93"
OUT93 = ROOT / "results" / "round93"
URL93 = "https://www.fpi.nsdl.co.in/Reports/Yearwise.aspx?RptType=6"
N_TESTS93 = 177  # 176 tests to round 92, 1 idea here
ALPHA93 = 0.05 / N_TESTS93
YEARS = range(2009, 2027)
READ_DAY = 3  # the F&O day of the next month on whose close the figure is read
FIT93 = (201002, 202012)
TEST93 = (202101, 202611)
MAX_SKIP = 0.10
GRID93 = [{"high": h} for h in ("above_zero", "above_median")]
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")  # fmt: skip
UA = {"User-Agent": "tickforge-research/1.0"}


def _open(req: urllib.request.Request) -> str:
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - NSDL's own report page
        body: bytes = resp.read()
    return body.decode("utf-8", "replace")


def download() -> dict[str, Any]:
    """Each year's page, chosen with the page's own year list (an ordinary form post)."""
    DATA93.mkdir(parents=True, exist_ok=True)
    first = _open(urllib.request.Request(URL93, headers=UA))
    hidden = dict(re.findall(r'name="(__[A-Z]+)" id="[^"]*" value="([^"]*)"', first))
    for y in YEARS:
        form = {**{k: html.unescape(v) for k, v in hidden.items()}, "__EVENTTARGET": "ddl", "__EVENTARGUMENT": "",
                "ddl": str(y)}  # fmt: skip
        data = urllib.parse.urlencode(form).encode()
        page = _open(urllib.request.Request(URL93, data=data, headers=UA))
        (DATA93 / f"{y}.html").write_text(page)
        hidden = dict(re.findall(r'name="(__[A-Z]+)" id="[^"]*" value="([^"]*)"', page)) or hidden
        time.sleep(2)
    md5 = {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(DATA93.glob("*.html"))}  # noqa: S324
    OUT93.mkdir(parents=True, exist_ok=True)
    save(OUT93 / "source_md5.json", md5)
    return {"pages": len(md5)}


def parse93(page: str, year: int) -> dict[int, float]:
    """yyyymm -> net equity investment (INR crore) from one yearly page; the first number after each month's name."""
    if f"Calendar Year - {year}" not in page:
        return {}
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
    t = t[t.find("Calendar Year INR Crores") :]
    out = {}
    for k, name in enumerate(MONTHS, start=1):
        m = re.search(rf"\b{name}\b(?: \*\*)? (-?[\d,]+(?:\.\d+)?)", t)
        if m:
            out[year * 100 + k] = float(m.group(1).replace(",", ""))
    return out


def flows() -> dict[int, float]:
    out: dict[int, float] = {}
    for y in YEARS:
        p = DATA93 / f"{y}.html"
        if p.exists():
            out.update(parse93(p.read_text(), y))
    return out


def signal(days: np.ndarray, fl: dict[int, float], high: str) -> tuple[np.ndarray, np.ndarray]:
    """(signal on reading days, reading-day mask): on the READ_DAY-th F&O day of each month, +1 if last month's flow
    was high, -1 if not; NaN elsewhere."""
    sig = np.full(len(days), np.nan)
    read = np.zeros(len(days), dtype=bool)
    mo = days // 100
    months = sorted(fl)
    for m in np.unique(mo).tolist():
        idx = np.flatnonzero(mo == m)
        if len(idx) < READ_DAY:
            continue
        i = idx[READ_DAY - 1]
        prev = m - 1 if m % 100 != 1 else (m // 100 - 1) * 100 + 12
        if prev not in fl:
            continue
        read[i] = True
        x = fl[prev]
        if high == "above_zero":
            sig[i] = 1.0 if x > 0 else -1.0
        else:
            past = [fl[k] for k in months if k < prev][-12:]
            if len(past) == 12:
                sig[i] = 1.0 if x > float(np.median(past)) else -1.0
    return sig, read


def run(leg: r77.Leg, sig: np.ndarray, read: np.ndarray, lo: int, hi: int, scale: float = 1.0,
        beta: float | None = None) -> tuple[np.ndarray, np.ndarray, float, float]:  # fmt: skip
    pos = r77.positions(sig, 0, read)
    if beta is None:
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT93), r77.market_monthly(leg, *FIT93)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, r77.daily_net(leg, pos, scale), lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    return (np.array(ks, dtype=np.int64), np.array([r[k] - beta * m[k] for k in ks]), beta,
            r77.skipped(leg, sig, lo, hi, read))  # fmt: skip


def main(stage: str) -> None:
    OUT93.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        print(download())
        return
    fl = flows()
    if stage == "check":
        want = [y * 100 + k for y in YEARS for k in range(1, 13) if 200901 <= y * 100 + k <= 202611]
        miss = [m for m in want if m not in fl]
        dc = {"months": len(fl), "missing": miss, "passes_plan_check": not miss,
              "median_flow": float(np.median([fl[m] for m in want if m in fl]))}  # fmt: skip
        save(OUT93 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT93 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    sigs = {g["high"]: signal(leg.days, fl, g["high"]) for g in GRID93}
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for g in GRID93:
            m, x, beta, skip = run(leg, *sigs[g["high"]], *FIT93, scale=scale)
            s = summarise(m, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
            rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
            print(g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(beta, 3))
        if stage == "gross":
            save(OUT93 / "gross.json", {"flows": [{"high": w["high"], "ann_return_before_costs": w["ann_return"],
                                                   "t_nw": w["t_nw"]} for w in rows]})  # fmt: skip
            return
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        keys = ("high", "beta", "sharpe", "t_nw", "ann_return")
        save(OUT93 / "fit.json", {"flows": rows})
        save(OUT93 / "frozen.json", {"flows": None if best is None else {k: best[k] for k in keys}})
        print("frozen", best is not None)
    elif stage == "test":
        rule = json.loads((OUT93 / "frozen.json").read_text())["flows"]
        if rule is None:
            raise SystemExit("nothing frozen")
        s_, rd = sigs[rule["high"]]
        m, x, _, _ = run(leg, s_, rd, *TEST93, beta=float(rule["beta"]))
        _, x15, _, _ = run(leg, s_, rd, *TEST93, scale=1.5, beta=float(rule["beta"]))
        v = judge(m, x, x15, ALPHA93)
        save(OUT93 / "test.json", {"flows": {"rule": rule, **v, "monthly": r77.pairs(m, x)}})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
