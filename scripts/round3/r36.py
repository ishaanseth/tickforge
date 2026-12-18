"""Round 36: shares entering the F&O ban (docs/round36_plan.md), idea 100.

Buy a share at the close of the first day it is in NSE's F&O ban and sell it H trading days later, against a short
Nifty position of the same value, on round 35's book with round 8's share prices and costs.

Usage: python r36.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from collections import Counter
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, qualifies, save
from r5common import LAST_DAY5, build
from r35 import Addition, Event, book35, columns, file_day_before, summary

OUT36 = ROOT / "results" / "round36"
DATA36 = ROOT / "data" / "nseban"
URL36 = "https://nsearchives.nseindia.com/archives/fo/sec_ban/fo_secban_{dmy}.csv"
FIRST36 = 20081201
N_TESTS36 = 100  # 99 tests in rounds 1 to 35 and the fund test, 1 idea here
ALPHA36 = 0.05 / N_TESTS36
HOLDS = (5, 10)
FILTERS = ("all", "fell")
FALL_DAYS = 5
PRIOR_DAYS = 80
MIN_PRIOR = 60
MAX_MISSING_FILES = 0.02
MIN_EVENTS = 50
MAX_MISSING = 0.10
HEADER36 = re.compile(r"(?i)securities in ban for trade date\s+(\d{1,2}-[a-z]+-\d{4})")


def parse_ban(text: str) -> tuple[int | None, list[str]]:
    """(trade date as yyyymmdd, symbols in the ban) from one of NSE's daily ban files."""
    m = HEADER36.search(text)
    day = None
    if m:
        d, mon, y = m.group(1).split("-")
        fmt = "%d-%B-%Y" if len(mon) > 3 else "%d-%b-%Y"
        dt = datetime.strptime(f"{d}-{mon.title()}-{y}", fmt)
        day = dt.year * 10000 + dt.month * 100 + dt.day
    syms = []
    for ln in text.splitlines()[1:]:
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) >= 2 and parts[0].isdigit() and parts[1]:
            syms.append(parts[1])
    return day, syms


def calendar36() -> list[int]:
    return [int(d) for d in build("nifty").dates if FIRST36 <= d <= LAST_DAY5]


def read_bans(days: list[int], data_dir: Path = DATA36) -> dict[int, list[str]]:
    """Trade date -> symbols in the ban, for each day whose file exists and names that date."""
    out = {}
    for d in days:
        p = data_dir / f"{d}.csv"
        if not p.exists():
            continue
        day, syms = parse_ban(p.read_text("utf-8", "replace"))
        if day == d:
            out[d] = syms
    return out


def entries(bans: dict[int, list[str]]) -> list[tuple[int, str]]:
    """(trade date, symbol) for each symbol on a day's list that was not on the last list read before it."""
    out = []
    prev: set[str] | None = None
    for d in sorted(bans):
        now = set(bans[d])
        if prev is not None:
            out += [(d, s) for s in sorted(now - prev)]
        prev = now
    return out


def download(data_dir: Path = DATA36) -> None:
    import urllib.error
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor

    data_dir.mkdir(parents=True, exist_ok=True)

    def one(d: int) -> None:
        p = data_dir / f"{d}.csv"
        if p.exists():
            return
        s = str(d)
        url = URL36.format(dmy=s[6:8] + s[4:6] + s[0:4])
        for _ in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310 - fixed host
                with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310 - fixed host
                    p.write_bytes(r.read())
                return
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return
                time.sleep(2)
            except (urllib.error.URLError, TimeoutError):
                time.sleep(2)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(one, calendar36()))


def md5s36(data_dir: Path = DATA36) -> dict[str, str]:
    return {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(data_dir.glob("*.csv"))}  # noqa: S324


def place36(panel: Any, ents: list[tuple[int, str]], cols: dict[tuple[int, str], int]) -> list[Event]:
    dates, have, close = panel.dates, panel.have, panel.close
    files = np.flatnonzero(have)
    pos = {int(i): k for k, i in enumerate(files)}
    out = []
    for d, sym in ents:
        k = file_day_before(dates, have, d, strict=True)
        at = int(np.searchsorted(dates, d))
        j = cols.get((int(dates[k]), sym), -1) if k >= 0 else -1
        entry = at if at < len(dates) and int(dates[at]) == d and have[at] else -1
        exits = {f"h{h}": int(files[pos[entry] + h]) if entry >= 0 and pos[entry] + h < len(files) else -1
                 for h in HOLDS}  # fmt: skip
        why = ""
        if entry < 0 or min(exits.values()) < 0:
            why = "no share file on the entry or exit day"
        elif j < 0:
            why = "not in the share files"
        elif k < PRIOR_DAYS or int(np.isfinite(close[k - PRIOR_DAYS + 1 : k + 1, j]).sum()) < MIN_PRIOR:
            why = "too little trading before"
        elif not all(np.isfinite(close[i, j]) for i in (entry, *exits.values())):
            why = "no close on a trading day"
        out.append(Event(Addition(d, d, sym, sym, f"{d}.csv"), j, entry, exits, why))
    return out


def fell(panel: Any, e: Event) -> bool:
    """The share's return over the FALL_DAYS share-file days to the close before the ban date is below zero."""
    files = np.flatnonzero(panel.have)
    k = int(np.searchsorted(files, e.entry)) - 1
    if k + 1 < FALL_DAYS:
        return False
    r = np.nan_to_num(panel.ret[files[k + 1 - FALL_DAYS : k + 1], e.col].astype(np.float64))
    return bool(np.prod(1.0 + r) - 1.0 < 0.0)


def chosen(panel: Any, events: list[Event], filt: str) -> list[Event]:
    if filt == "all":
        return events
    return [e for e in events if not e.why and fell(panel, e)]


def fit36(panel: Any, events: list[Event]) -> dict[str, Any]:
    import r8

    rows = []
    for h in HOLDS:
        for f in FILTERS:
            ev = chosen(panel, events, f)
            st, b = summary(panel, book35(panel, ev, f"h{h}"), *r8.FIT8)
            st.pop("monthly")
            n = sum(1 for e in ev if not e.why and r8.FIT8[0] <= e.add.announced <= r8.FIT8[1])
            rows.append({"hold": h, "filter": f, **st, "beta": b, "events": n, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "into_the_ban", "fit": list(r8.FIT8), "grid": rows, "qualifying": len(good), "frozen": frozen}


def passes36(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA36)


def test36(panel: Any, events: list[Event], rule: dict[str, Any]) -> dict[str, Any]:
    import r8

    hi = int(panel.dates[-1])
    x = f"h{rule['hold']}"

    def run(p: Any, lo: int, top: int) -> dict[str, Any]:
        return summary(p, book35(p, chosen(p, events, rule["filter"]), x), lo, top, rule["beta"])[0]

    main = run(panel, r8.TEST_START8, hi)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(panel, cost_scale=2.0), r8.TEST_START8, hi),
        "2017_2021": run(panel, r8.TEST_START8, 20211231),
        "2022_on": run(panel, 20220101, hi),
    }
    return {
        "idea": "into_the_ban",
        "rule": {"hold": rule["hold"], "filter": rule["filter"]},
        "beta": rule["beta"],
        "test": [r8.TEST_START8, hi],
        **main,
        "bar": ALPHA36,
        "passes": passes36(main),
        "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()},
    }


def check36(panel: Any, days: list[int], bans: dict[int, list[str]], events: list[Event]) -> dict[str, Any]:
    import r8

    def window(lo: int, hi: int) -> dict[str, Any]:
        n_days = sum(1 for d in days if lo <= d <= hi)
        n_files = sum(1 for d in bans if lo <= d <= hi)
        inside = [e for e in events if lo <= e.add.announced <= hi]
        placed = [e for e in inside if not e.why]
        return {
            "trading_days": n_days,
            "files": n_files,
            "missing_files": 1.0 - n_files / n_days if n_days else 1.0,
            "entries": len(inside),
            "placed": len(placed),
            "missing_share": 1.0 - len(placed) / len(inside) if inside else 1.0,
            "dropped": dict(Counter(e.why for e in inside if e.why)),
        }

    fit = window(*r8.FIT8)
    test = window(r8.TEST_START8, LAST_DAY5)
    by_year: dict[str, dict[str, int]] = {}
    for d in days:
        y = by_year.setdefault(str(d // 10000), {"trading_days": 0, "files": 0, "entries": 0, "placed": 0})
        y["trading_days"] += 1
        y["files"] += int(d in bans)
    for e in events:
        y = by_year[str(e.add.announced // 10000)]
        y["entries"] += 1
        y["placed"] += int(not e.why)
    ok = all(
        w["missing_files"] <= MAX_MISSING_FILES and w["placed"] >= MIN_EVENTS and w["missing_share"] <= MAX_MISSING
        for w in (fit, test)
    )
    top = Counter(e.add.symbol for e in events).most_common(20)
    return {"fit": fit, "test": test, "by_year": by_year, "most_entries": top, "passes": ok}


def main(stage: str) -> None:
    OUT36.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        save(OUT36 / "source_md5.json", md5s36())
        return
    import r8

    days = calendar36()
    bans = read_bans(days)
    ents = entries(bans)
    panel = r8.load()
    need: dict[int, set[str]] = {}
    for d, s in ents:
        k = file_day_before(panel.dates, panel.have, d, strict=True)
        if k >= 0:
            need.setdefault(int(panel.dates[k]), set()).add(s)
    events = place36(panel, ents, columns(panel, need, DATA36 / "cols36.pkl"))
    if stage == "check":
        out = check36(panel, days, bans, events)
        save(OUT36 / "data_check.json", out)
        save(OUT36 / "source_md5.json", md5s36())
        print(json.dumps(out, indent=1))
        return
    if not json.loads((OUT36 / "data_check.json").read_text())["passes"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        out = fit36(panel, events)
        save(OUT36 / "into_the_ban_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {"hold": fz["hold"], "filter": fz["filter"], "params": ["hold", "filter"],
                                          "beta": fz["beta"], "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT36 / "frozen.json", {"into_the_ban": frozen})
        for r in out["grid"]:
            print(r["hold"], r["filter"], r["events"], round(r["ann_return"], 4), round(r["t_nw"], 2),
                  r["years_up"], r["years"], round(r["beta"], 3), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # fit years with no costs, a description only
        out = fit36(replace(panel, cost_scale=0.0), events)
        rows = [{"hold": r["hold"], "filter": r["filter"], "ann_return_before_costs": r["ann_return"],
                 "t_nw": r["t_nw"]} for r in out["grid"]]  # fmt: skip
        save(OUT36 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT36 / "frozen.json").read_text())["into_the_ban"]
        if rule is None:
            print("nothing frozen")
            return
        out = test36(panel, events, rule)
        save(OUT36 / "into_the_ban_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
