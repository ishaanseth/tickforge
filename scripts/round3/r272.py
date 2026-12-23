"""Round 272: pooled smart-beta and secondary index changes (docs/round272_plan.md), idea 377.

From the close of the first trading day after each change notice to the close before the change takes effect, buy
the shares added to (and short the shares dropped from) the Nifty Midcap 150, Smallcap 250 and five factor indices,
each leg hedged with a Nifty future the other way. Stock futures where the share has one on the entry day, else
shares (additions only). Equal shares of capital across the open legs each day.

Usage: python r272.py download | events | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import ohlc250
import r35
import r250
import r251
import r258
from pit import judge
from r3common import ROOT, save, summarise
from r5common import build, market, side_costs

OUT272 = ROOT / "results" / "round272"
DATA272 = ROOT / "data" / "niftyidx272"
SITE = "https://www.niftyindices.com"
AGENT = "tickforge-research/1.0"
N_TESTS272 = 378  # ideas 377 and 378 counted in this batch
ALPHA272 = 0.05 / N_TESTS272
FIRST, LAST = 20160502, 20261216  # first F&O file on disk; last share file
FIT272 = (201605, 202012)
TEST272 = (202101, 202611)
PRIOR_DAYS, MIN_PRIOR, MIN_LEGS, MAX_MISSING = 80, 60, 20, 0.10

KEEP = re.compile(
    r35.KEEP.pattern + r"|reconstitut|review|momentum|low volatility|alpha|quality|midcap|smallcap|strategy"
)
DROP = re.compile(
    r35.DROP.pattern + r"|nifty ipo|sme emerge|launch|esg|government bond|bharat bond|target maturity|corporate bond"
    r"|psu bond|fixed income"
)
POOLED = {
    "niftymidcap150": "Nifty Midcap 150",
    "niftysmallcap250": "Nifty Smallcap 250",
    "nifty200momentum30": "Nifty200 Momentum 30",
    "niftymidcap150momentum50": "Nifty Midcap150 Momentum 50",
    "nifty100lowvolatility30": "Nifty100 Low Volatility 30",
    "niftyalpha50": "Nifty Alpha 50",
    "nifty200quality30": "Nifty200 Quality 30",
}
TIERS = {"nifty50", "niftynext50", "nifty100"}
# Amendment 1: changes deferred in March 2020 (effective date -> [(announced on or before, deferral notice date)]).
DEFERRED = {20200327: [(20200319, 20200323), (20200323, 20200325)]}


# ------------------------------------------------------------------ notices


def wanted(d: int, name: str, title: str) -> bool:
    return FIRST <= d <= LAST and name.lower().endswith(".pdf") and bool(KEEP.search(title)) and not DROP.search(title)


def notices(data_dir: Path = DATA272) -> list[tuple[int, str, str]]:
    items = r35.listing((data_dir / r35.LIST_FILE).read_text("utf-8", "replace"))
    return sorted({(d, n, t) for d, n, t in items if wanted(d, n, t)})


def download(data_dir: Path = DATA272) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)

    def get(url: str, path: Path) -> None:
        subprocess.run(["curl", "-sS", "-f", "-A", AGENT, "--max-time", "60", "-o", str(path), url], check=True)

    get(SITE + "/press-release", data_dir / r35.LIST_FILE)
    for _, name, _ in notices(data_dir):
        if not (data_dir / name).exists():
            get(f"{SITE}/Press_Release/{name}", data_dir / name)
            time.sleep(0.3)


def md5s(data_dir: Path = DATA272) -> dict[str, str]:
    names = [r35.LIST_FILE, *sorted({n for _, n, _ in notices(data_dir)})]
    return {n: hashlib.md5((data_dir / n).read_bytes()).hexdigest() for n in names if (data_dir / n).exists()}  # noqa: S324


# ------------------------------------------------------------------ reading the notices


def heading_key(head: str) -> str:
    k = re.sub(r"[^a-z0-9]", "", head.lower())
    for tail in ("nochange", "index"):
        k = k.removesuffix(tail)
    return k


@dataclass
class Row:
    announced: int
    effective: int
    index: str
    symbol: str
    action: str  # "add" or "delete"
    notice: str


def read_notice(d: int, name: str, text: str, names: dict[str, str]) -> tuple[list[Row], set[str], int]:
    """(rows for the pooled indices, symbols in a tier section, rows without a symbol) of one notice."""
    first = r35.effective(text)
    rows: list[Row] = []
    tier: set[str] = set()
    nosym = 0
    for head, lines in r35.sections(text):
        k = heading_key(head)
        if k not in POOLED and k not in TIERS:
            continue
        eff = r35.effective("\n".join(lines)) or first
        for which, action in ((r35.INCLUDED, "add"), (r35.EXCLUDED, "delete")):
            for company, sym in r35.table(lines, which):
                s = sym or names.get(r35.norm(company))
                if k in TIERS:
                    if s:
                        tier.add(s)
                    continue
                if not s or eff is None:
                    nosym += 1
                    continue
                rows.append(Row(d, eff, POOLED[k], s, action, name))
    return rows, tier, nosym


def parse(docs: Iterable[tuple[int, str, str]]) -> dict[str, Any]:
    """Rows per pooled index with tier moves and repeats removed, then netted per share and effective date."""
    docs = sorted(docs)
    names = r35.name_symbols(t for _, _, t in docs)
    rows: list[Row] = []
    drops: list[dict[str, Any]] = []
    nosym = 0
    for d, name, text in docs:
        got, tier, ns = read_notice(d, name, text, names)
        nosym += ns
        for r in got:
            if r.symbol in tier:
                drops.append({**asdict(r), "why": "tier move"})
            else:
                rows.append(r)
    merged: list[Row] = []
    for r in rows:  # a repeat for the same index and direction before the change is one row
        same = [m for m in merged if (m.index, m.symbol, m.action) == (r.index, r.symbol, r.action)
                and r.announced <= m.effective and m.notice != r.notice]  # fmt: skip
        if same:
            same[-1].effective = r.effective
        elif not any(asdict(m) == asdict(r) for m in merged):
            merged.append(r)
    net: dict[tuple[str, int], list[Row]] = {}
    for r in merged:
        net.setdefault((r.symbol, r.effective), []).append(r)
    events = []
    for (sym, eff), rs in sorted(net.items(), key=lambda kv: (min(r.announced for r in kv[1]), kv[0])):
        score = sum(1 if r.action == "add" else -1 for r in rs)
        ev = {"symbol": sym, "announced": min(r.announced for r in rs), "effective": eff,
              "indices": sorted({r.index for r in rs}), "action": "add" if score > 0 else "delete"}  # fmt: skip
        if score == 0:
            drops.append({**ev, "action": "", "why": "netted out"})
        else:
            events.append(ev)
    return {"rows": [asdict(r) for r in merged], "events": events, "drops": drops, "rows_without_symbol": nosym}


def load_docs(data_dir: Path = DATA272) -> list[tuple[int, str, str]]:
    return [(d, n, r35.pdf_text(n, data_dir)) for d, n, _ in notices(data_dir)]


# ------------------------------------------------------------------ placing events and the book


def exit_day(ev: dict[str, Any]) -> tuple[int, int]:
    """(date before which the leg is closed, date after which it is closed) under the plan and amendment 1."""
    for until, notice in DEFERRED.get(ev["effective"], []):
        if ev["announced"] <= until:
            return 0, notice
    return ev["effective"], 0


def place(events: list[dict[str, Any]], dates: np.ndarray, syms: np.ndarray, close: np.ndarray,
          traded: np.ndarray) -> list[dict[str, Any]]:  # fmt: skip
    """Each event with its column, entry and exit day indices, instrument and reason if dropped."""
    col = {str(s): j for j, s in enumerate(syms)}
    out = []
    for ev in events:
        e = dict(ev)
        before, after = exit_day(ev)
        ref = int(np.searchsorted(dates, ev["announced"], "right")) - 1
        entry = ref + 1
        ex = int(np.searchsorted(dates, before, "left")) - 1 if before else int(np.searchsorted(dates, after, "right"))
        j = col.get(ev["symbol"], -1)
        why = ""
        if entry >= len(dates) or ex >= len(dates) or ev["effective"] > LAST:
            why = "after the data"
        elif j < 0:
            why = "not in the share files"
        elif ref < PRIOR_DAYS or int(np.isfinite(close[ref - PRIOR_DAYS + 1 : ref + 1, j]).sum()) < MIN_PRIOR:
            why = "listed too recently"
        elif ex <= entry:
            why = "entry not before exit"
        elif not np.isfinite(close[entry, j]):
            why = "no close on entry day"
        elif not traded[entry, j] and ev["action"] == "delete":
            why = "deletion without a future"
        elif not np.isfinite(close[ex, j]):
            why = "stopped trading"
        e.update({"col": j, "entry": entry, "exit": ex, "future": bool(j >= 0 and entry < len(dates)
                  and traded[min(entry, len(dates) - 1), j]), "why": why})  # fmt: skip
        if not why:
            e.update({"entry_day": int(dates[entry]), "exit_day": int(dates[ex])})
        out.append(e)
    return out


def data() -> dict[str, Any]:
    dates, syms, sret = r251.share_returns()
    fret, traded = r251.futures_returns(dates, syms, sret)
    z = ohlc250.load()
    m = build("nifty")
    mk = dict(zip(m.dates.astype(int).tolist(), np.nan_to_num(market(m)).tolist(), strict=True))
    nifty = np.array([mk.get(int(d), 0.0) for d in dates])
    return {"dates": dates, "syms": syms, "sret": sret, "fret": fret, "traded": traded,
            "close": z["close"].astype(np.float64), "nifty": nifty}  # fmt: skip


def leg_cost(future: bool, scale: float) -> float:
    """Cost of opening or of closing one hedged leg (half a round trip of the leg and of the Nifty hedge)."""
    hb, hs = side_costs("nifty", scale)
    rt = r251.round_trip(scale) if future else r258.round_trip(scale)
    return rt / 2.0 + (hb + hs) / 2.0


def book(d: dict[str, Any], placed: list[dict[str, Any]], scale: float = 1.0, gross: bool = False,
         side: str = "both") -> tuple[np.ndarray, np.ndarray, dict[str, int]]:  # fmt: skip
    """(days, daily return on capital, counts) of the pooled book."""
    dates, sret, fret, nifty = d["dates"], d["sret"], d["fret"], d["nifty"]
    T = len(dates)
    pnl, npos, csum = np.zeros(T), np.zeros(T), np.zeros(T)
    counts = {"legs": 0, "futures": 0, "shares": 0, "missing_days": 0}
    for e in placed:
        if e["why"] or (side != "both" and e["action"] != side):
            continue
        j, a, b, sign = e["col"], e["entry"], e["exit"], 1.0 if e["action"] == "add" else -1.0
        counts["legs"] += 1
        counts["futures" if e["future"] else "shares"] += 1
        for k in range(a + 1, b + 1):
            r = fret[k, j] if e["future"] else np.nan
            if not np.isfinite(r):
                r = sret[k, j]
            if not np.isfinite(r):
                counts["missing_days"] += 1
                r = nifty[k]
            pnl[k] += sign * (r - nifty[k])
            npos[k] += 1
        if not gross:
            c = leg_cost(e["future"], scale)
            csum[a] += c
            csum[b] += c
    held = npos > 0
    denom = np.maximum(np.maximum(npos, np.r_[npos[1:], 0.0]), 1.0)
    out = np.where(held, pnl / np.maximum(npos, 1), 0.0) - csum / denom
    return dates, out, counts


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def check(placed: list[dict[str, Any]]) -> dict[str, Any]:
    by_design = {"tier move", "netted out", "deletion without a future", "listed too recently", "stopped trading"}
    res: dict[str, Any] = {}
    for name, (lo, hi) in (("fit", FIT272), ("test", TEST272)):
        evs = [e for e in placed if lo <= e["announced"] // 100 <= hi]
        legs = [e for e in evs if not e["why"]]
        missing = [e for e in evs if e["why"] and e["why"] not in by_design]
        reasons: dict[str, int] = {}
        for e in evs:
            reasons[e["why"] or "placed"] = reasons.get(e["why"] or "placed", 0) + 1
        res[name] = {"events": len(evs), "legs": len(legs), "legs_add": sum(e["action"] == "add" for e in legs),
                     "legs_delete": sum(e["action"] == "delete" for e in legs),
                     "legs_futures": sum(e["future"] for e in legs), "reasons": reasons,
                     "missing_share": len(missing) / max(len(evs), 1)}  # fmt: skip
    res["ok"] = all(res[w]["legs"] >= MIN_LEGS and res[w]["missing_share"] <= MAX_MISSING for w in ("fit", "test"))
    return res


def main(stage: str) -> None:
    OUT272.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        save(OUT272 / "md5s.json", md5s())
        return
    if stage == "events":
        p = parse(load_docs())
        save(OUT272 / "events.json", p)
        print(len(p["rows"]), "rows", len(p["events"]), "events", len(p["drops"]), "drops")
        return
    p = json.loads((OUT272 / "events.json").read_text())
    d = data()
    placed = place(p["events"], d["dates"], d["syms"], d["close"], d["traded"])
    if stage == "check":
        res = check(placed)
        res["per_index_year"] = {}
        for r in p["rows"]:
            key = f"{r['index']} {r['announced'] // 10000}"
            res["per_index_year"][key] = res["per_index_year"].get(key, 0) + 1
        save(OUT272 / "data_check.json", res)
        save(OUT272 / "placed.json", [{k: v for k, v in e.items() if k not in ("col", "entry", "exit")}
                                      for e in placed])  # fmt: skip
        print(json.dumps({k: res[k] for k in ("fit", "test", "ok")}, indent=1))
        return
    if not json.loads((OUT272 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        days, r, counts = book(d, placed, gross=stage == "gross")
        s = summarise(*r250.monthly(days, r, *FIT272))
        print(stage, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"])
        if stage == "gross":
            save(OUT272 / "gross.json", {"ann_return_before_costs": s["ann_return"], "t_nw": s["t_nw"],
                                         "years_up": s["years_up"], "years": s["years"]})  # fmt: skip
            return
        save(OUT272 / "fit.json", {**s, "qualifies": qualifies(s), "counts_all_years": counts})
        save(OUT272 / "frozen.json", {"setting": "pooled, one setting" if qualifies(s) else None})
    elif stage == "test":
        if json.loads((OUT272 / "frozen.json").read_text())["setting"] is None:
            raise SystemExit("nothing frozen")
        m, x = r250.monthly(*book(d, placed)[:2], *TEST272)
        _, x15 = r250.monthly(*book(d, placed, 1.5)[:2], *TEST272)
        v = judge(m, x, x15, ALPHA272)
        extra = {"costs_x2": summarise(*r250.monthly(*book(d, placed, 2.0)[:2], *TEST272))["ann_return"]}
        for side in ("add", "delete"):
            extra[side] = summarise(*r250.monthly(*book(d, placed, side=side)[:2], *TEST272))["ann_return"]
        half = len(m) // 2
        extra["first_half"] = summarise(m[:half], x[:half])["ann_return"]
        extra["second_half"] = summarise(m[half:], x[half:])["ann_return"]
        save(OUT272 / "test.json", {**v, "extra": extra})
        save(OUT272 / "test_pooled.json", {"monthly": [[int(a), float(b)] for a, b in zip(m, x, strict=True)]})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")}, extra)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
