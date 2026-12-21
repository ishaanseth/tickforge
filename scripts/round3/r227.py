"""Round 227: following foreign investors into sectors (docs/round227_plan.md), idea 317.

At each new NSDL fortnightly sector report, score round 6's sectors by foreign portfolio investors' equity net
investment over the last F fortnights over their equity assets under custody, hold the k highest in round 6's hedged
book until the next report, judged beyond the Nifty. Data: NSDL's public FPI pages.

Usage: python r227.py download [test] | check | fit | gross | test
"""

from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.request
from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import numpy as np
import r6
from pit import judge
from r3common import ROOT, save, summarise

OUT227 = ROOT / "results" / "round227"
DATA227 = ROOT / "data" / "nsdl227"
N_TESTS227 = 317  # 316 tests to round 226, 1 idea here
ALPHA227 = 0.05 / N_TESTS227
FIT227 = (20120501, 20201231)
TEST227 = (20210101, 20261130)
LAG_DAYS = 15
GRID227 = [{"f": f, "k": k} for f in (1, 3) for k in (2, 3)]
BASE = "https://www.fpi.nsdl.co.in/web"
LIST_URL = f"{BASE}/Reports/FPI_Fortnightly_Selection.aspx"
UA = {"User-Agent": "Mozilla/5.0 (research client)"}
SECTORS227 = ("it", "bank", "auto", "fmcg", "pharma", "metal", "realty", "energy")
MAP227 = {
    "Software & Services": "it",
    "Banks": "bank",
    "Automobiles & Auto Components": "auto",
    "Food, Beverages & Tobacco": "fmcg",
    "Household & Personal Products": "fmcg",
    "Pharmaceuticals & Biotechnology": "pharma",
    "Metals & Mining": "metal",
    "Realty": "realty",
    "Oil & Gas": "energy",
    "Utilities": "energy",
}
MONTHS = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                          "dec"))}  # fmt: skip

Report = dict[str, tuple[float, float]]  # sector -> (equity AUC at the fortnight's start, equity net investment)


def report_day(name: str) -> int:
    """yyyymmdd from a page name such as FIIInvestSector_June302026.html."""
    m = re.search(r"_([A-Za-z]+?)(\d{1,2})(\d{4})\.html$", name)
    if m is None:
        raise ValueError(name)
    return int(m.group(3)) * 10000 + MONTHS[m.group(1)[:3].lower()] * 100 + int(m.group(2))


def num(s: str) -> float:
    s = s.replace(",", "").strip()
    return float(s) if re.fullmatch(r"-?\d+(\.\d+)?", s) else float("nan")


def parse_report(text: str) -> Report:
    """Per round 6 sector: the equity assets under custody in rupees at the latest fortnight's start (the AUC column
    before the last net investment) and that fortnight's equity net investment in rupees."""
    rows = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.S | re.I):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, flags=re.S | re.I)]  # fmt: skip
        if any(cells):
            rows.append(cells)
    head = next(r for r in rows if any(c.startswith("Net Investment") for c in r))
    groups = [c for c in head if c]  # AUC (start), [net investment ...], AUC (end)
    n_ni = sum(1 for c in groups if c.startswith("Net Investment"))
    subs = next(r for r in rows if r[:2] == ["Sr. No.", "Sectors"])
    sub = (len(subs) - 2) // (2 * len(groups))  # columns per group and currency: Equity first, then Debt, ...
    step = 2 * sub  # rupees, then dollars
    width = 2 + step * len(groups)
    out: dict[str, list[float]] = {}
    for r in rows:
        if len(r) != width:
            continue
        name = re.sub(r"[\d#*]+$", "", r[1]).strip()
        key = MAP227.get(name)
        if key is None:
            continue
        # the AUC before the last fortnight: the start AUC plus all but the last net investment
        auc = num(r[2]) + sum(num(r[2 + step * (1 + j)]) for j in range(n_ni - 1))
        ni = num(r[2 + step * n_ni])
        a = out.setdefault(key, [0.0, 0.0])
        a[0] += auc
        a[1] += ni
    return {k: (v[0], v[1]) for k, v in out.items()}


def decode(raw: bytes) -> str:
    """Some NSDL pages are saved as UTF-16, the rest as single-byte text."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or raw[1:200:2].count(0) > 50:
        return raw.decode("utf-16", errors="replace")
    return raw.decode("latin1")


def pages(listing: str) -> list[str]:
    return sorted(set(re.findall(r"FIIInvestSector_[A-Za-z]+\d+\.html", listing)), key=report_day)


def download(test: bool) -> None:
    DATA227.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(LIST_URL, headers=UA)  # noqa: S310
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310
        listing = r.read().decode("latin1")
    lo, hi = (20201201, TEST227[1]) if test else (20120101, 20201231)
    for name in pages(listing):
        d = report_day(name)
        f = DATA227 / f"{d}.html"
        if not lo <= d <= hi or f.exists():
            continue
        url = f"{BASE}/StaticReports/Fortnightly_Sector_wise_FII_Investment_Data/{name}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:  # noqa: S310
            f.write_bytes(r.read())
        time.sleep(1.0)
    print(len(list(DATA227.glob("*.html"))), "pages")


def load_reports(lo: int, hi: int) -> dict[int, Report]:
    out = {}
    for f in sorted(DATA227.glob("*.html")):
        d = int(f.stem)
        if lo <= d <= hi:
            try:
                rep = parse_report(decode(f.read_bytes()))
            except StopIteration:
                continue
            if all(k in rep and np.isfinite(rep[k][0]) and np.isfinite(rep[k][1]) and rep[k][0] > 0
                   for k in SECTORS227):  # fmt: skip
                out[d] = rep
    return out


def usable_from(d: int) -> int:
    x = date(d // 10000, d // 100 % 100, d % 100) + timedelta(days=LAG_DAYS)
    return x.year * 10000 + x.month * 100 + x.day


def weights(p: r6.Panel, reps: dict[int, Report], f: int, k: int) -> r6.Weights:
    days = sorted(reps)
    rebal: list[int] = []
    picks: list[r6.Pick | None] = []
    for i in range(f - 1, len(days)):
        j = int(np.searchsorted(p.dates, usable_from(days[i])))
        if j >= len(p.dates):
            break
        window = days[i - f + 1 : i + 1]
        score = {s: sum(reps[d][s][1] for d in window) / reps[window[0]][s][0] for s in SECTORS227}
        order = sorted(score, key=lambda s: (score[s], s), reverse=True)
        if rebal and rebal[-1] == j:
            picks[-1] = {s: 1.0 / k for s in order[:k]}
            continue
        rebal.append(j)
        picks.append({s: 1.0 / k for s in order[:k]})
    return r6.hold_choice(len(p.dates), np.array(rebal, dtype=np.int64), picks, list(SECTORS227))


def main(stage: str, arg: str = "") -> None:
    if stage == "download":
        download(arg == "test")
        return
    OUT227.mkdir(parents=True, exist_ok=True)
    p = r6.load()
    if stage == "check":
        reps = load_reports(20120201, FIT227[1])
        files = [int(f.stem) for f in DATA227.glob("*.html") if 20120201 <= int(f.stem) <= FIT227[1]]
        expected = 2 * 12 * 9 - 2  # February 2012 to December 2020, two a month
        res: dict[str, Any] = {"pages": len(files), "parsed_all_sectors": len(reps), "expected": expected,
                               "share": len(reps) / expected}  # fmt: skip
        res["passes_plan_check"] = res["share"] >= 0.9
        save(OUT227 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT227 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        reps = load_reports(20120201, FIT227[1])
        pp = replace(p, cost_scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID227:
            r = r6.book6(pp, weights(pp, reps, g["f"], g["k"]))
            months, x, b = r6.beyond(pp, r, *FIT227)
            s = summarise(months, x)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
            rows.append({**g, **s, "beta": b, "qualifies": qual,
                         "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], round(b, 2))
        if stage == "gross":
            save(OUT227 / "gross.json", [{**g, "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                                         for g, r in zip(GRID227, rows, strict=True)])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT227 / "fit.json", {"grid": rows})
        save(OUT227 / "frozen.json", {"sector_flows": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        print("frozen", None if best is None else {k: best[k] for k in ("f", "k")})
        return
    if stage == "test":
        rule = json.loads((OUT227 / "frozen.json").read_text())["sector_flows"]
        if rule is None:
            raise SystemExit("nothing frozen")
        reps = load_reports(20120201, TEST227[1])
        f, k, beta = int(rule["f"]), int(rule["k"]), float(rule["beta"])

        def run(scale: float) -> tuple[np.ndarray, np.ndarray]:
            pp = replace(p, cost_scale=scale)
            months, x, _ = r6.beyond(pp, r6.book6(pp, weights(pp, reps, f, k)), *TEST227, beta)
            return months, x

        m, x = run(1.0)
        _, x15 = run(1.5)
        out = {"rule": {"f": f, "k": k, "beta": beta}, **judge(m, x, x15, ALPHA227),
               "monthly": [[int(a), float(v)] for a, v in zip(m, x, strict=True)]}  # fmt: skip
        save(OUT227 / "test.json", out)
        print({c: out[c] for c in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2] if len(sys.argv) > 2 else "")
