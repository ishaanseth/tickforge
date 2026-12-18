"""Round 35: shares added to the Nifty 50 (docs/round35_plan.md), idea 99.

Buy each share added to the Nifty 50 at the close of the first trading day after the announcement and sell it at
the close of an exit day before it joins, against a short Nifty position of the same value. The book holds the
open additions in equal shares of capital each day (reset to equal shares each day at no cost; trades are charged
only when an addition opens or closes) and is flat otherwise. Share prices and costs come from round 8.

Usage: python r35.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import html
import json
import pickle
import re
import subprocess
import sys
import time
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, qualifies, save, summarise
from r5common import LAST_DAY5, side_costs

OUT35 = ROOT / "results" / "round35"
DATA35 = ROOT / "data" / "niftyidx"
SITE = "https://www.niftyindices.com"
LIST_URL = SITE + "/press-release"
LIST_FILE = "press_release.htm"
FIRST_YEAR = 2007
N_TESTS35 = 99  # 98 tests in rounds 1 to 34 and the fund test, 1 idea here
ALPHA35 = 0.05 / N_TESTS35
PRIOR_DAYS = 80
MIN_PRIOR = 60
MIN_EVENTS = 10
MAX_MISSING = 0.10
EXITS = ("rebalance", "early")
# Amendment of 18 December 2026, after the first data check and before any return was read: two old names that no
# later notice prints with a symbol, each checked against the NSE share file on its announcement day.
BY_HAND = {"infrastructure development finance": "IDFC", "sesa goa": "SESAGOA"}

KEEP = re.compile(
    r"(?i)replac|change|inclusion|exclusion|revision|semi-annual|maintenance|rebalanc|merger|demerger|amalgamation|scheme"
)
DROP = re.compile(r"(?i)fixed income|bond|g-sec|gilt|debt|sdl|ipo index|fpi|t-bill|money market|treasury")
ITEM = re.compile(r'data-date="([^"]+)"[^>]*>\s*<p>[^<]*</p>\s*<a href=\'([^\']+)\'[^>]*>([^<]+)</a>')
HEAD = re.compile(r"^\s*(?:\(\d+\)|\d+\s*[\).]|[a-zA-Z]\))\s+(\S.*?)\s*$")
NIFTY50 = re.compile(r"(?i)^(?:s&p\s+)?(?:cnx\s+)?nifty(?:\s*50)?(?:\s+index)?\s*:?$")
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
EFFECTIVE = re.compile(
    r"(?is)(?:effective\s+from|w\.?\s*e\.?\s*f\.?|effective\s+date\s+of\s+the\s+above\s+changes\s+would\s+be)"
    r"\s*,?\s*(?:the\s+)?((?:" + MONTHS + r")\s+\d{1,2}\s*,?\s*\d{4})"
)
ROW = re.compile(r"^\s*(\d{1,2})\s+(\S.*?)(?:\s{2,}([A-Z0-9&\-]{2,20}))?\s*$")
HEADER = re.compile(r"(?i)sr\.?\s*no|company\s+name|^\s*(?:sr|no)\.?\s*$")
INCLUDED = ("being included", "will be included", "following inclusion")
EXCLUDED = ("being excluded", "will be excluded", "following exclusion")


# ------------------------------------------------------------------ the press release list and notices


def to_int(d: datetime) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def listing(text: str) -> list[tuple[int, str, str]]:
    """(yyyymmdd, notice file name, title) for each item on the press release list."""
    out = []
    for d, url, title in ITEM.findall(text):
        out.append((to_int(datetime.strptime(d, "%b %d, %Y")), url.rsplit("/", 1)[-1], html.unescape(title).strip()))
    return out


def wanted(d: int, name: str, title: str) -> bool:
    return (
        FIRST_YEAR * 10000 <= d <= LAST_DAY5
        and name.lower().endswith(".pdf")
        and bool(KEEP.search(title))
        and not DROP.search(title)
    )


def notices(data_dir: Path = DATA35) -> list[tuple[int, str, str]]:
    items = listing((data_dir / LIST_FILE).read_text("utf-8", "replace"))
    return [(d, n, t) for d, n, t in items if wanted(d, n, t)]


def download(data_dir: Path = DATA35) -> None:
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)

    def get(url: str) -> bytes:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310 - fixed host
        with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 - fixed host
            out: bytes = r.read()
            return out

    (data_dir / LIST_FILE).write_bytes(get(LIST_URL))
    items = listing((data_dir / LIST_FILE).read_text("utf-8", "replace"))
    for d, name, title in items:
        path = data_dir / name
        if wanted(d, name, title) and not path.exists():
            path.write_bytes(get(f"{SITE}/Press_Release/{name}"))
            time.sleep(0.2)


def md5s35(data_dir: Path = DATA35) -> dict[str, str]:
    names = [LIST_FILE, *sorted({n for _, n, _ in notices(data_dir)})]
    return {n: hashlib.md5((data_dir / n).read_bytes()).hexdigest() for n in names if (data_dir / n).exists()}  # noqa: S324


def pdf_text(name: str, data_dir: Path = DATA35) -> str:
    """The notice's text laid out as on the page (pdftotext -layout), cached beside it."""
    cache = data_dir / "txt" / (Path(name).stem + ".txt")
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pdftotext", "-layout", str(data_dir / name), str(cache)], check=False, capture_output=True)
    return cache.read_text("utf-8", "replace") if cache.exists() else ""


# ------------------------------------------------------------------ reading a notice


def sections(text: str) -> list[tuple[str, list[str]]]:
    """(heading, lines) for each numbered or lettered section of a notice."""
    out: list[tuple[str, list[str]]] = []
    for ln in text.splitlines():
        m = HEAD.match(ln)
        if m and len(m.group(1)) < 60 and not m.group(1)[0].isdigit():
            out.append((m.group(1).strip(), []))
        elif out:
            out[-1][1].append(ln)
    return out


def effective(text: str) -> int | None:
    m = EFFECTIVE.search(text)
    if not m:
        return None
    s = re.sub(r"\s*,\s*", ", ", " ".join(m.group(1).split()))
    s = re.sub(r"(\d)\s+(\d{4})$", r"\1, \2", s)
    return to_int(datetime.strptime(s, "%B %d, %Y"))


def table(lines: Iterable[str], which: tuple[str, ...]) -> list[tuple[str, str | None]]:
    """(company name, symbol or None) for the rows of the table after a line containing one of `which`. The table
    ends at the next heading phrase or at the first line that is neither a row, a header nor blank."""
    out: list[tuple[str, str | None]] = []
    inside = False
    for ln in lines:
        low = ln.lower()
        if any(w in low for w in INCLUDED + EXCLUDED):
            inside = any(w in low for w in which)
            continue
        if not inside or not ln.strip() or HEADER.search(ln):
            continue
        m = ROW.match(ln)
        if m is None:
            inside = False
            continue
        out.append((m.group(2).strip(), m.group(3)))
    return out


def norm(name: str) -> str:
    s = name.lower().replace("&", " and ")
    s = re.sub(r"\(.*?\)|\*", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    words = [w for w in s.split() if w not in ("ltd", "limited", "the", "co", "company")]
    return " ".join(words)


def name_symbols(texts: Iterable[str]) -> dict[str, str]:
    """Normalised company name -> symbol, from every table row in every notice that prints both."""
    out: dict[str, str] = {}
    for text in texts:
        for _, lines in sections(text):
            for name, sym in table(lines, INCLUDED) + table(lines, EXCLUDED):
                if sym:
                    out.setdefault(norm(name), sym)
    return out


@dataclass
class Addition:
    announced: int
    effective: int
    name: str
    symbol: str | None
    notice: str


def additions(docs: Iterable[tuple[int, str, str]]) -> list[Addition]:
    """Nifty 50 additions from (date, file name, text) notices, oldest first. A share announced again before it
    joins is one addition with the first announcement date and the latest notice's effective date."""
    out: list[Addition] = []
    for d, name, text in sorted(docs):
        eff = effective(text)
        for head, lines in sections(text):
            if not NIFTY50.match(head) or eff is None:
                continue
            for company, sym in table(lines, INCLUDED):
                same = [a for a in out if norm(a.name) == norm(company) and d <= a.effective]
                if same:
                    same[-1].effective = eff
                    same[-1].symbol = same[-1].symbol or sym
                else:
                    out.append(Addition(d, eff, company, sym, name))
    return out


def with_symbols(adds: list[Addition], names: dict[str, str]) -> list[Addition]:
    found = {**{norm(k): v for k, v in BY_HAND.items()}, **names}
    return [replace(a, symbol=a.symbol or found.get(norm(a.name))) for a in adds]


def load_additions(data_dir: Path = DATA35) -> list[Addition]:
    docs = [(d, n, pdf_text(n, data_dir)) for d, n, _ in notices(data_dir)]
    return with_symbols(additions(docs), name_symbols(t for _, _, t in docs))


# ------------------------------------------------------------------ placing additions in round 8's panel


def columns(panel: Any, wanted_days: dict[int, set[str]], cache: Path | None = None) -> dict[tuple[int, str], int]:
    """(day, symbol) -> round 8 panel column, matched through that day's share file as rounds 10 and 19 did."""
    import r8

    if cache is not None and cache.exists():
        got: dict[tuple[int, str], int] = pickle.loads(cache.read_bytes())  # noqa: S301 - written by this script
        if all((d, s) in got for d, syms in wanted_days.items() for s in syms):
            return got
    rows = [r8.read_cm(int(d)) for d in panel.dates.tolist()]
    link: dict[str, str] = {}
    for rs in rows:
        for r in rs or []:
            if r.isin:
                link.setdefault(r.symbol, r.isin)

    def base(r: Any) -> str:
        return str(r.isin or link.get(r.symbol, "SYM:" + r.symbol))

    parent = r8.chain_isins(rows, base)

    def root(k: str) -> str:
        while k in parent:
            k = parent[k]
        return k

    col = {k: j for j, k in enumerate(panel.isin)}
    out: dict[tuple[int, str], int] = {}
    for d, rs in zip(panel.dates.tolist(), rows, strict=True):
        syms = wanted_days.get(int(d))
        if not syms:
            continue
        for r in rs or []:
            if r.symbol in syms and r.series in r8.SERIES:
                out[(int(d), r.symbol)] = col.get(root(base(r)), -1)
    if cache is not None:
        cache.write_bytes(pickle.dumps(out))
    return out


@dataclass
class Event:
    add: Addition
    col: int  # -1 when not placed
    entry: int  # day index of the buying close
    exits: dict[str, int]  # exit name -> day index of the selling close
    why: str  # "" when placed, else the reason it was dropped


def file_day_before(dates: np.ndarray, have: np.ndarray, d: int, strict: bool) -> int:
    """Index of the last day with a share file on or before d (strictly before when strict), or -1."""
    k = int(np.searchsorted(dates, d, "left" if strict else "right")) - 1
    while k >= 0 and not have[k]:
        k -= 1
    return k


def place(panel: Any, adds: list[Addition], cols: dict[tuple[int, str], int]) -> list[Event]:
    dates, have, close = panel.dates, panel.have, panel.close
    out = []
    for a in adds:
        ref = file_day_before(dates, have, a.announced, strict=False)
        nxt = [int(i) for i in np.flatnonzero(have & (dates > a.announced))]
        entry = nxt[0] if nxt else -1
        reb = file_day_before(dates, have, a.effective, strict=True)
        early = file_day_before(dates, have, int(dates[reb]), strict=True) if reb > 0 else -1
        j = cols.get((int(dates[ref]), a.symbol or ""), -1) if ref >= 0 else -1
        why = ""
        if a.effective > LAST_DAY5 or entry < 0:
            why = "after the data"
        elif not a.symbol:
            why = "no symbol"
        elif j < 0:
            why = "not in the share files"
        elif ref < PRIOR_DAYS or int(np.isfinite(close[ref - PRIOR_DAYS + 1 : ref + 1, j]).sum()) < MIN_PRIOR:
            why = "too little trading before"
        elif early < entry:
            why = "entry after exit"
        elif not (np.isfinite(close[entry, j]) and np.isfinite(close[reb, j]) and np.isfinite(close[early, j])):
            why = "no close on a trading day"
        out.append(Event(a, j, entry, {"rebalance": reb, "early": early}, why))
    return out


# ------------------------------------------------------------------ the book


def book35(panel: Any, events: list[Event], exit_name: str) -> np.ndarray:
    """Daily return on capital: the open additions in equal shares, less Nifty's close to close."""
    import r8

    buy, sell = r8.stock_costs(panel.cost_scale)
    fbuy, fsell = side_costs("nifty", panel.cost_scale)
    expiry = set(panel.expiry.tolist())
    live = [(e.col, e.entry, e.exits[exit_name]) for e in events if not e.why]
    out = np.full(len(panel.dates), np.nan)
    for i in np.flatnonzero(panel.have):
        before = [j for j, a, b in live if a < i <= b]  # held over close i-1 to close i
        after = [j for j, a, b in live if a <= i < b]  # held after close i
        r = 0.0
        if before:
            r = float(np.mean(np.nan_to_num(panel.ret[i, before].astype(np.float64)))) - float(panel.nifty_rc[i])
            if i in expiry:
                r -= fbuy + fsell
        w0: dict[int, float] = {}
        for j in before:
            w0[j] = w0.get(j, 0.0) + 1.0 / len(before)
        w1: dict[int, float] = {}
        for j in after:
            w1[j] = w1.get(j, 0.0) + 1.0 / len(after)
        cost = 0.0
        if set(w0) != set(w1):
            for j in set(w0) | set(w1):
                d = w1.get(j, 0.0) - w0.get(j, 0.0)
                cost += buy * max(d, 0.0) + sell * max(-d, 0.0)
        dh = float(bool(after)) - float(bool(before))
        cost += fsell * max(dh, 0.0) + fbuy * max(-dh, 0.0)
        out[i] = r - cost
    return out


def summary(panel: Any, r: np.ndarray, lo: int, hi: int, beta: float | None = None) -> tuple[dict[str, Any], float]:
    import r8

    months, x, b = r8.beyond8(panel, r, lo, hi, beta)
    st = summarise(months, x)
    st["monthly"] = [[int(m), float(v)] for m, v in zip(months, x, strict=True)]
    return st, b


def fit35(panel: Any, events: list[Event]) -> dict[str, Any]:
    import r8

    rows = []
    for x in EXITS:
        st, b = summary(panel, book35(panel, events, x), *r8.FIT8)
        st.pop("monthly")
        rows.append({"exit": x, **st, "beta": b, "qualifies": qualifies(st)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": "index_additions", "fit": list(r8.FIT8), "grid": rows, "qualifying": len(good), "frozen": frozen}


def passes35(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA35)


def test35(panel: Any, events: list[Event], rule: dict[str, Any]) -> dict[str, Any]:
    import r8

    hi = int(panel.dates[-1])
    main, _ = summary(panel, book35(panel, events, rule["exit"]), r8.TEST_START8, hi, rule["beta"])
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": summary(
            replace(panel, cost_scale=2.0),
            book35(replace(panel, cost_scale=2.0), events, rule["exit"]),
            r8.TEST_START8,
            hi,
            rule["beta"],
        )[0],
        "2017_2021": summary(panel, book35(panel, events, rule["exit"]), r8.TEST_START8, 20211231, rule["beta"])[0],
        "2022_on": summary(panel, book35(panel, events, rule["exit"]), 20220101, hi, rule["beta"])[0],
    }
    return {
        "idea": "index_additions",
        "rule": {"exit": rule["exit"]},
        "beta": rule["beta"],
        "test": [r8.TEST_START8, hi],
        **main,
        "bar": ALPHA35,
        "passes": passes35(main),
        "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()},
    }


def check35(panel: Any, events: list[Event]) -> dict[str, Any]:
    import r8

    def window(lo: int, hi: int) -> dict[str, Any]:
        inside = [e for e in events if lo <= e.add.announced <= hi]
        placed = [e for e in inside if not e.why]
        missing = 1.0 - len(placed) / len(inside) if inside else 1.0
        return {"additions": len(inside), "placed": len(placed), "missing_share": missing}

    fit = window(r8.FIT8[0], r8.FIT8[1])
    test = window(r8.TEST_START8, LAST_DAY5)
    by_year: dict[int, list[int]] = {}
    for e in events:
        y = e.add.announced // 10000
        by_year.setdefault(y, [0, 0])
        by_year[y][0] += 1
        by_year[y][1] += int(not e.why)
    ok = all(w["placed"] >= MIN_EVENTS and w["missing_share"] <= MAX_MISSING for w in (fit, test))
    days = panel.dates
    listed = [
        {
            "announced": e.add.announced,
            "effective": e.add.effective,
            "name": e.add.name,
            "symbol": e.add.symbol,
            "notice": e.add.notice,
            "entry": int(days[e.entry]) if e.entry >= 0 else None,
            "exit_rebalance": int(days[e.exits["rebalance"]]) if e.exits["rebalance"] >= 0 else None,
            "dropped": e.why,
        }
        for e in events
    ]
    return {
        "fit": fit,
        "test": test,
        "by_year": {str(y): {"additions": v[0], "placed": v[1]} for y, v in sorted(by_year.items())},
        "passes": ok,
        "additions": listed,
    }


def main(stage: str) -> None:
    OUT35.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        save(OUT35 / "source_md5.json", md5s35())
        return
    import r8

    adds = load_additions()
    panel = r8.load()
    need: dict[int, set[str]] = {}
    for a in adds:
        k = file_day_before(panel.dates, panel.have, a.announced, strict=False)
        if k >= 0 and a.symbol:
            need.setdefault(int(panel.dates[k]), set()).add(a.symbol)
    events = place(panel, adds, columns(panel, need, DATA35 / "cols35.pkl"))
    if stage == "check":
        out = check35(panel, events)
        save(OUT35 / "data_check.json", out)
        save(OUT35 / "source_md5.json", md5s35())
        print(json.dumps({k: v for k, v in out.items() if k != "additions"}, indent=1))
        for e in out["additions"]:
            print(e["announced"], e["effective"], e["symbol"], e["name"][:40], e["entry"], e["exit_rebalance"],
                  e["dropped"])  # fmt: skip
        return
    if not json.loads((OUT35 / "data_check.json").read_text())["passes"]:
        print("the data check failed, so nothing is fitted")
        return
    if stage == "fit":
        out = fit35(panel, events)
        save(OUT35 / "index_additions_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {"exit": fz["exit"], "params": ["exit"], "beta": fz["beta"],
                                          "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT35 / "frozen.json", {"index_additions": frozen})
        for r in out["grid"]:
            print(r["exit"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 3), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # fit years with no costs, a description only
        gp = replace(panel, cost_scale=0.0)
        out = fit35(gp, events)
        rows = [{"exit": r["exit"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                for r in out["grid"]]  # fmt: skip
        save(OUT35 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT35 / "frozen.json").read_text())["index_additions"]
        if rule is None:
            print("nothing frozen")
            return
        out = test35(panel, events, rule)
        save(OUT35 / "index_additions_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
