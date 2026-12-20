"""Round 103: high dividend yield (docs/round103_plan.md), idea 190.

Round 10's long-short stock-futures book, scored at each monthly expiry by the share's dividends over the last 365
days against its price, both from Yahoo (split-adjusted alike).

Usage: python r103.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

import futbook
import numpy as np
import r10
from r3common import ROOT, save
from r5common import parse_ohlc
from r10 import Ctx10, Here, Idea10, grid

OUT103 = ROOT / "results" / "round103"
DATA103 = ROOT / "data" / "div103"
N_TESTS103 = 190  # 189 tests to round 102, 1 idea here
ALPHA103 = 0.05 / N_TESTS103
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1356998400&period2={now}&interval=1d&events=div"
MAX_STALE = 5


def download(syms: list[str]) -> dict[str, str]:
    DATA103.mkdir(parents=True, exist_ok=True)
    md5 = {}
    for s in syms:
        f = DATA103 / f"{s}.json"
        if not f.exists():
            url = URL.format(t=urllib.parse.quote(s + ".NS"), now=int(time.time()))
            req = urllib.request.Request(url, headers={"User-Agent": "tickforge-research"})  # noqa: S310
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                    f.write_bytes(resp.read())
            except OSError:
                continue
            time.sleep(0.3)
        md5[s] = hashlib.md5(f.read_bytes()).hexdigest()  # noqa: S324
    OUT103.mkdir(parents=True, exist_ok=True)
    save(OUT103 / "source_md5.json", md5)
    return md5


def parse(obj: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, list[tuple[int, float]]] | None:
    """(days, closes, [(ex-date, amount)]) from a Yahoo chart response; None without history."""
    res = (obj.get("chart") or {}).get("result") or []
    if not res or not res[0].get("timestamp"):
        return None
    d, _, cl = parse_ohlc(obj)
    off = int(res[0].get("meta", {}).get("gmtoffset", 0))
    divs = []
    for e in ((res[0].get("events") or {}).get("dividends") or {}).values():
        a = float(e.get("amount", 0.0))
        if a > 0:
            x = datetime.fromtimestamp(int(e["date"]) + off, tz=timezone.utc)
            divs.append((x.year * 10000 + x.month * 100 + x.day, a))
    return d, cl, sorted(divs)


def dividend_yield(series: tuple[np.ndarray, np.ndarray, list[tuple[int, float]]], day: int) -> float:
    d, cl, divs = series
    j = int(np.searchsorted(d, day, side="right")) - 1
    if j < 0 or float(r10._days(np.array([float(day)]))[0] - r10._days(np.array([float(d[j])]))[0]) > MAX_STALE:
        return math.nan
    lo = int(r10._days(np.array([float(day)]))[0]) - 365
    paid = sum(a for x, a in divs if x <= day and int(r10._days(np.array([float(x)]))[0]) > lo)
    return paid / float(cl[j]) if paid > 0 and cl[j] > 0 else math.nan


def make_idea(data: dict[str, tuple[np.ndarray, np.ndarray, list[tuple[int, float]]]], c: Ctx10) -> Idea10:
    def yld(h: Here, sym: str, q: dict[str, Any]) -> float:
        s = data.get(sym)
        return math.nan if s is None else dividend_yield(s, int(c.days[h.t]))

    return Idea10(yld, grid(n=(10, 20)))


def main(stage: str) -> None:
    c = r10.load10()
    if stage == "download":
        md5 = download(sorted({s for day in c.fut for s in day}))
        print(len(md5), "files")
        return
    data = {}
    for f in sorted(DATA103.glob("*.json")):
        got = parse(json.loads(f.read_text()))
        if got is not None:
            data[f.stem] = got
    idea = make_idea(data, c)
    if stage == "test":
        frozen = OUT103 / "frozen.json"
        if not frozen.exists() or not json.loads(frozen.read_text())["yield"]:
            print("nothing frozen")
            return
    res = futbook.run(stage, OUT103, "yield", idea, ALPHA103, c)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
