"""Paper trading for round 62's frozen book (docs/paper62.md).

Round 62's four parts passed their one test on 2021 to November 2026. This script keeps a forward record from
January 2027, with no money in. It downloads NSE's daily F&O and share files and Yahoo's prices for the four ETFs
over a short window, rebuilds the four parts with the research code unchanged (rounds 12, 56, 59 and 61), weights
them with the weights frozen in results/round62/frozen.json, and writes:

- paper/round62/ledger.csv: each finished month's part returns and the book's, after costs;
- paper/round62/summary.json and paper/round62/README.md: the record so far beside the test's numbers;
- paper/round62/orders/YYYYMMDD.json: on the days the book trades, what it buys and sells at that day's close.

The only change from the research data is the share returns used for the corporate-action check and for part C's
scores: here they are each day's close over NSE's previous close (round 8's rule for moves beyond 40%), without
round 8's ISIN chains or Yahoo split events. `replay` measures what that changes on months the test already saw.

Usage: python paper62.py fetch | update | daily | replay
"""

from __future__ import annotations

import csv
import io
import json
import math
import sys
import time
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import r8
import r10
import r12
import r56
import r59
import r61
import r62diag
from r3common import ROOT, monthly, save, summarise
from r7 import urls as fo_urls
from r9 import file_for
from r10 import Ctx10, Period10, contract, price

DATA_P = ROOT / "data" / "paper62"
OUT_P = ROOT / "paper" / "round62"
FROZEN = ROOT / "results" / "round62" / "frozen.json"
TEST = ROOT / "results" / "round62" / "test.json"
PAPER_START = 202701  # the first month counted
WINDOW_FROM = 20261101  # one full period before the first counted month
ORDERS_FROM = 20261218  # the day the record started; orders are written for this day and each one after
PARTS = ("dearest_options", "away_from_max_pain", "month_winners", "etf_switching")
NEXT_CLOSE = {"away_from_max_pain": "away_next_close", "month_winners": "winners_next_close"}  # docs/METHOD.md rule 1
SERIES = (*PARTS, *NEXT_CLOSE.values())
LATE_DAYS = 4  # a weekday with no file this many days later is taken as a holiday
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "months")

Series = dict[int, float]


# ------------------------------------------------------------------ files


def weekdays(first: int, last: int) -> list[int]:
    a = datetime.strptime(str(first), "%Y%m%d").date()
    b = datetime.strptime(str(last), "%Y%m%d").date()
    out = []
    while a <= b:
        if a.weekday() < 5:
            out.append(a.year * 10000 + a.month * 100 + a.day)
        a += timedelta(days=1)
    return out


def ymd(d: date) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def month_end(m: int) -> int:
    """The last calendar day of month m (yyyymm), as yyyymmdd."""
    nxt = date(m // 100 + (m % 100 == 12), m % 100 % 12 + 1, 1)
    return ymd(nxt - timedelta(days=1))


def _get(url: str) -> bytes:
    import http.client
    import urllib.error
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"})  # noqa: S310
    for _ in range(4):  # a dropped connection is retried; a missing file (HTTP error) is not
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                body: bytes = resp.read()
                return body
        except urllib.error.HTTPError:
            return b""
        except (http.client.IncompleteRead, urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(5)
    return b""


def fetch(data_dir: Path = DATA_P, today: date | None = None, first: int = WINDOW_FROM) -> dict[str, Any]:
    """Download the missing F&O and share files from `first` to today, and Yahoo's ETF prices."""
    today = today or datetime.now(timezone.utc).date()
    (data_dir / "fo").mkdir(parents=True, exist_ok=True)
    (data_dir / "cm").mkdir(parents=True, exist_ok=True)
    (data_dir / "etf").mkdir(parents=True, exist_ok=True)
    holidays_path = data_dir / "holidays.json"
    holidays = set(json.loads(holidays_path.read_text())) if holidays_path.exists() else set()
    got, missing = 0, []
    for d in weekdays(first, ymd(today)):
        if d in holidays:
            continue
        for kind, make in (("fo", fo_urls), ("cm", r8.cm_urls)):
            path = data_dir / kind / f"{d}.zip"
            if path.exists():
                continue
            for url in make(d):
                body = _get(url)
                if body[:2] == b"PK":
                    path.write_bytes(body)
                    got += 1
                    break
            time.sleep(0.25)
        if not (data_dir / "fo" / f"{d}.zip").exists():
            missing.append(d)
            if ymd(today - timedelta(days=LATE_DAYS)) > d:
                holidays.add(d)
    holidays_path.write_text(json.dumps(sorted(holidays)))
    now = int(time.time())
    for name in r56.ETFS:
        body = _get(r56.URL.format(t=name + ".NS", now=now))
        if body.startswith(b"{"):
            (data_dir / "etf" / f"{name}.json").write_bytes(body)
        time.sleep(1)
    return {"downloaded": got, "missing_weekdays": missing}


# ------------------------------------------------------------------ the context


def share_returns(days: np.ndarray, data_dir: Path) -> dict[str, np.ndarray]:
    """Each symbol's close over NSE's previous close for each day, moves beyond round 8's limit set to zero; NaN
    where the day has no share file or the symbol did not trade."""
    out: dict[str, np.ndarray] = {}
    for i, d in enumerate(days.tolist()):
        rows = r8.read_cm(int(d), data_dir)
        for row in rows or []:
            if row.series not in r8.SERIES:
                continue
            r = float(r8.clean_returns(np.array([row.close]), np.array([row.prev]))[0])
            x = out.setdefault(row.symbol, np.full(len(days), np.nan))
            if not math.isfinite(x[i]) or row.series == "EQ":
                x[i] = r
    for x in out.values():
        x[0] = np.nan  # the window's first day has no span before it
    return out


def context(data_dir: Path, first: int = WINDOW_FROM, last: int = 99999999) -> Ctx10:
    days = np.array(sorted(int(p.stem) for p in (data_dir / "fo").glob("*.zip") if first <= int(p.stem) <= last))
    fut, opt = [], {}
    for i, d in enumerate(days.tolist()):
        f, o = r10.read10(data_dir / "fo" / f"{d}.zip", d)
        fut.append(f)
        if o:
            opt[i] = o
    return Ctx10(days, fut, opt, share_returns(days, data_dir), np.zeros(len(days)))


def fo_text(data_dir: Path, d: int) -> str:
    with zipfile.ZipFile(data_dir / "fo" / f"{d}.zip") as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        return z.read(name).decode("utf-8", "replace")


# ------------------------------------------------------------------ the four parts, as frozen


def part_dearest(c: Ctx10, data_dir: Path, scale: float = 1.0) -> Series:
    ps = r12.periods12(c)
    book: r12.Book12 = {}
    for p in ps:
        book[p.month] = {
            leg: r12.parse12(fo_text(data_dir, int(c.days[i])), int(c.days[i]), p.expiry)
            for leg, i in (("entry", p.entry), ("exit", p.exit))
        }
    run = r12.Run12(c, book, r12.Costs(scale), {})
    res = r12.run_idea(run, ps, r12.IDEAS12["dearest"], {"k": 20})
    return {int(m): float(v) for m, v in zip(res.months, res.net, strict=True)}


def opts59(c: Ctx10, data_dir: Path, before: int = 1) -> dict[int, dict[str, np.ndarray]]:
    out = {}
    for a, b in zip(c.expiries, c.expiries[1:], strict=False):
        i = b - before
        if i > a:
            out[i] = r59.parse59(fo_text(data_dir, int(c.days[i])), int(c.days[b]))
    return out


def part_away(c: Ctx10, data_dir: Path, scale: float = 1.0) -> Series:
    ms = r59.months59(c, opts59(c, data_dir), 1)
    if not ms:
        return {}
    return {int(m): float(v) for m, v in r59.run59(ms, -1, 0, 999999, scale)["series"]}


def part_winners(c: Ctx10, scale: float = 1.0) -> Series:
    ms = r61.months61(c, "month")
    if not ms:
        return {}
    return {int(m): float(v) for m, v in r61.run61(ms, 20, 0, 999999, scale)["series"]}


def etf_data(data_dir: Path) -> r56.Data56 | None:
    """Round 56's data from Yahoo's files, on the ETFs' own trading days, with round 56's rule for moves beyond 15%
    and no index to compare them with (such a move is set to zero)."""
    got = {}
    for name in r56.ETFS:
        path = data_dir / "etf" / f"{name}.json"
        if not path.exists():
            return None
        got[name] = r56.parse_adj(json.loads(path.read_text()))
    cal = np.unique(np.concatenate([d for d, _ in got.values()]))
    closes, rets, haves, log = [], [], [], {}
    for name, (dd, cc) in got.items():
        close = r56.on_calendar(cal, dd, cc)
        r, log[name] = r56.fix_splits(r56.day_returns(close), None, cal)
        closes.append(close)
        rets.append(r)
        haves.append(np.isin(cal, dd))
    return r56.Data56(cal, np.column_stack(closes), np.column_stack(rets), log, np.column_stack(haves))


def part_etf(d: r56.Data56 | None, scale: float = 1.0, through: int | None = None, first: int = WINDOW_FROM) -> Series:
    """Calendar months that have ended by `through` (yyyymmdd), from `first`'s month on."""
    if d is None:
        return {}
    daily, _ = r56.book56(d, 6, 1, scale=scale)
    last = int(d.dates[-1]) if through is None else through
    mo, x = monthly(d.dates, daily, first // 100 * 100 + 1, last)
    done = last // 100 if month_done(last) else last // 100 - 1
    return {int(m): float(v) for m, v in zip(mo, x, strict=True) if m <= done}


def month_done(d: int) -> bool:
    """Whether d is the month's last weekday."""
    nxt = datetime.strptime(str(d), "%Y%m%d").date() + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt.month != d // 100 % 100


def part_away_next(c: Ctx10, data_dir: Path, scale: float = 1.0) -> Series:
    """B under docs/METHOD.md rule 1: ranked two trading days before expiry, traded from the next close."""
    ms = r62diag.lagged_b(c, opts59(c, data_dir, 2))
    return {int(m): float(v) for m, v in r59.run59(ms, -1, 0, 999999, scale)["series"]} if ms else {}


def part_winners_next(c: Ctx10, scale: float = 1.0) -> Series:
    """C under docs/METHOD.md rule 1, as r62diag.py ran it."""
    ms = r62diag.lagged_c(c)
    return {int(m): float(v) for m, v in r61.run61(ms, 20, 0, 999999, scale)["series"]} if ms else {}


def all_parts(c: Ctx10, data_dir: Path, scale: float = 1.0) -> dict[str, Series]:
    last = int(c.days[-1]) if len(c.days) else None
    return {
        "dearest_options": part_dearest(c, data_dir, scale),
        "away_from_max_pain": part_away(c, data_dir, scale),
        "month_winners": part_winners(c, scale),
        "etf_switching": part_etf(etf_data(data_dir), scale, last),
        "away_next_close": part_away_next(c, data_dir, scale),
        "winners_next_close": part_winners_next(c, scale),
    }


# ------------------------------------------------------------------ the ledger


def ledger(parts: dict[str, Series], weights: dict[str, float], first: int = PAPER_START) -> list[dict[str, Any]]:
    """One row per month from `first` for which every part has a finished return; a part's return is the one its
    own round gives, which is zero in a month it skips."""
    months = sorted(set.intersection(*(set(s) for s in parts.values()))) if parts else []
    rows = []
    for m in months:
        if m < first:
            continue
        row: dict[str, Any] = {"month": m}
        for k in parts:
            row[k] = parts[k][m]
        row["book"] = sum(weights[k] * parts[k][m] for k in PARTS)
        if all(v in parts for v in NEXT_CLOSE.values()):
            row["book_next_close"] = sum(weights[k] * parts[NEXT_CLOSE.get(k, k)][m] for k in PARTS)
        rows.append(row)
    for key, out in (("book", "growth"), ("book_next_close", "growth_next_close")):
        growth = 1.0
        for row in rows:
            if key in row:
                growth *= 1.0 + row[key]
                row[out] = growth
    return rows


def write_ledger(rows: list[dict[str, Any]], out_dir: Path, as_of: int) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    cols = [k for k in (*SERIES, "book", "growth", "book_next_close", "growth_next_close") if rows and k in rows[0]]
    w.writerow(["month", *(cols or [*PARTS, "book", "growth"])])
    for r in rows:
        w.writerow([r["month"], *(f"{r[k]:.6f}" for k in cols)])
    (out_dir / "ledger.csv").write_text(buf.getvalue())
    summary: dict[str, Any] = {"as_of": as_of, "months": len(rows), "first_month": PAPER_START}
    if rows:
        mo = np.array([r["month"] for r in rows], dtype=np.int64)
        x = np.array([r["book"] for r in rows])
        s = summarise(mo, x) if len(rows) >= 2 else {}
        summary.update({"total_return": rows[-1]["growth"] - 1.0, "months_up": int((x > 0).sum()),
                        "mean_month": float(x.mean()), **{k: s[k] for k in KEEP if k in s}})  # fmt: skip
        if "growth_next_close" in rows[-1]:
            summary["total_return_next_close"] = rows[-1]["growth_next_close"] - 1.0
    save(out_dir / "summary.json", summary)
    return summary


def pct(x: float) -> str:
    return f"{100 * x:.2f}%".replace("-", "−")


def write_readme(rows: list[dict[str, Any]], summary: dict[str, Any], out_dir: Path) -> None:
    test = json.loads(TEST.read_text()) if TEST.exists() else {}
    lines = [
        "# Round 62 paper record",
        "",
        "Written by `scripts/round3/paper62.py`; do not edit by hand. No money is traded. Returns are after each "
        "part's own costs, per rupee of notional, and each month's book is the parts weighted as frozen in "
        "`results/round62/frozen.json`. The record counts from January 2027; the test before it (2021 to November "
        f"2026) earned {pct(test.get('mean_month', math.nan))} a month on average.",
        "",
        f"Data through {summary['as_of']}. Months finished: {summary['months']}.",
        "",
    ]
    if rows:
        lines += [
            f"So far: {pct(summary['total_return'])} in all, {summary['months_up']} of {summary['months']} months "
            f"up, {pct(summary['mean_month'])} a month on average.",
            "",
            "| Month | A. Dearest options | B. Away from max pain | C. Month's winners | D. ETF switch | Book | "
            "Book, next close |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        lines += [
            f"| {r['month']} | " + " | ".join(pct(r[k]) for k in PARTS) + f" | **{pct(r['book'])}** | "
            f"{pct(r.get('book_next_close', math.nan))} |"
            for r in rows
        ]
    else:
        lines.append("No month has finished yet.")
    lines += [
        "",
        "The last column trades B and C at the close after their signal, as `docs/METHOD.md` now requires: the book "
        "as frozen ranks them at the close it trades at, which daily data cannot fill. Under that rule round 62 did "
        "not pass its test, so the next-close column is the one to judge it by.",
        "",
        "The trades for each day the book trades are in [`orders/`](orders/).",
    ]
    (out_dir / "README.md").write_text("\n".join(lines) + "\n")


# ------------------------------------------------------------------ orders


@dataclass(frozen=True)
class Next:
    """The trading day `last`, the stock expiry after it, and the last expiry on or before it."""

    last: int
    expiry: int
    prev_expiry_index: int | None


def next_expiry_of(c: Ctx10, i: int) -> int | None:
    """The coming stock expiry as seen on day i: the earliest one most stock futures list."""
    counts: dict[int, int] = {}
    for fut in c.fut[i].values():
        e = r10.next_expiry(fut, int(c.days[i]) - 1)
        if e is not None:
            counts[e] = counts.get(e, 0) + 1
    if not counts:
        return None
    top = max(counts.values())
    return min(e for e, n in counts.items() if n * 2 >= top)


def weekdays_between(a: int, b: int) -> int:
    return max(len(weekdays(a, b)) - 2, 0) if b > a else -1


def truncate(c: Ctx10, i: int) -> Ctx10:
    """The context as it stood at the close of day index i."""
    return Ctx10(c.days[: i + 1], c.fut[: i + 1], {k: v for k, v in c.opt.items() if k <= i},
                 {s: x[: i + 1] for s, x in c.cash.items()}, c.mkt[: i + 1])  # fmt: skip


def orders(c: Ctx10, data_dir: Path, etf: r56.Data56 | None) -> dict[str, Any]:
    """The book's trades at the last day's close, as each part's rule would place them; empty if none."""
    if not len(c.days):
        return {}
    i = len(c.days) - 1
    day = int(c.days[i])
    out: dict[str, Any] = {}
    e = next_expiry_of(c, i)
    prev = [k for k in c.expiries if k < i]
    gap_days = weekdays_between(day, e) if e is not None else -1
    if e is not None and prev and gap_days in (0, 1):
        a = prev[-1]
        when = f"at the next trading day's close, held to the {e} expiry's close"
        if gap_days == 0:  # the rule as frozen: ranked and traded at this close
            when = f"at this close, held to the {e} expiry's close"
        tag = "" if gap_days == 0 else "_next_close"
        c_list = winners_picks(c, i, a, e)
        if c_list is not None:
            out["month_winners" + tag] = {"buy": c_list[0], "sell": c_list[1], "trade": when}
        b_list = away_picks(c, i, e, data_dir)
        if b_list is not None:
            out["away_from_max_pain" + tag] = {"buy": b_list[0], "sell": b_list[1], "trade": when}
    if prev and prev[-1] == i - 1 and e is not None:
        p = Period10(i - 1, i, i, e, e // 100)
        iv = {s: r12.atm_iv(c, s, p) for s in r12.universe(c, p)}
        ranked = sorted(((v, s) for s, v in iv.items() if math.isfinite(v)), key=lambda x: (-x[0], x[1]))[:20]
        legs = []
        entry = r12.parse12(fo_text(data_dir, day), day, e)
        for v, s in ranked:
            f0 = price(contract(c.fut[i].get(s), e))
            pair = r12.atm_pair(entry.get(s), f0) if math.isfinite(f0) else None
            if pair is not None:
                legs.append({"symbol": s, "strike": float(pair[0][0]), "iv": round(float(v), 4)})
        out["dearest_options"] = {"sell_straddles": legs, "hedge": "delta with the stock future at each close",
                                  "close_at": "the close of the day before the next expiry"}  # fmt: skip
    hit = np.flatnonzero(etf.dates == day) if etf is not None else np.zeros(0, np.int64)
    if etf is not None and month_done(day) and len(hit):
        t = int(hit[0])
        me = r56.month_ends(etf.dates[: t + 1])
        if len(me) > 6:
            w = r56.choose(etf.close, t, int(me[-7]), 1, r56.CASH, 6)
            held = [r56.ETFS[j] for j in np.flatnonzero(w > 0)]
            out["etf_switching"] = {"hold_next_month": held or ["cash"], "trade_at": "the next trading day's close"}
    if out:
        out = {"as_of": day, **out}
    return out


def winners_picks(c: Ctx10, i: int, a: int, e: int) -> tuple[list[str], list[str]] | None:
    """Round 61's 20 buys and 20 sells, ranked on the month's share returns through day i."""
    cand = []
    for sym, fut in c.fut[i].items():
        sc = r61.compounded(c.cash.get(sym), a + 1, i)
        if math.isfinite(price(contract(fut, e))) and math.isfinite(sc):
            cand.append((sc, sym))
    if len(cand) < 80:
        return None
    cand.sort(key=lambda x: (-x[0], x[1]))
    return [s for _, s in cand[:20]], [s for _, s in cand[-20:]]


def away_picks(c: Ctx10, i: int, e: int, data_dir: Path) -> tuple[list[str], list[str]] | None:
    """Round 59's 20 buys (max pain furthest below the future) and 20 sells, from day i's file."""
    gaps = []
    for sym, rows in r59.parse59(fo_text(data_dir, int(c.days[i])), e).items():
        g = r59.pain_gap(rows, price(contract(c.fut[i].get(sym), e)))
        if math.isfinite(g):
            gaps.append((g, sym))
    if len(gaps) < 80:
        return None
    gaps.sort(key=lambda x: (x[0], x[1]))
    return [s for _, s in gaps[:20]], [s for _, s in gaps[-20:]]


# ------------------------------------------------------------------ stages


def update(data_dir: Path = DATA_P, out_dir: Path = OUT_P) -> dict[str, Any]:
    c = context(data_dir)
    weights = json.loads(FROZEN.read_text())["weights"]
    rows = ledger(all_parts(c, data_dir), weights)
    as_of = int(c.days[-1]) if len(c.days) else 0
    summary = write_ledger(rows, out_dir, as_of)
    write_readme(rows, summary, out_dir)
    etf = etf_data(data_dir)
    written = []
    for i, d in enumerate(c.days.tolist()):
        path = out_dir / "orders" / f"{d}.json"
        if d < ORDERS_FROM or path.exists():
            continue
        o = orders(truncate(c, i), data_dir, etf)
        if o:
            path.parent.mkdir(parents=True, exist_ok=True)
            save(path, o)
            written.append(d)
    return {"as_of": as_of, "months": len(rows), "orders_written": written}


def replay(lo: int = 202601, hi: int = 202611) -> dict[str, Any]:
    """Rebuild the parts from the research files over months the test saw, the way the paper record will, and
    compare them with round 62's own parts. Needs the research data (make data-nsefo and round 8's share files)."""
    import tempfile

    import r62

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for kind in ("fo", "cm", "etf"):
            (t / kind).mkdir()
        first = ymd(datetime.strptime(f"{lo}01", "%Y%m%d").date() - timedelta(days=45))
        for d in weekdays(first, month_end(hi)):
            for kind, src in (("fo", file_for(d)), ("cm", r8.DATA8 / "cm" / f"{d}.zip")):
                if src is not None and src.exists():
                    (t / kind / f"{d}.zip").symlink_to(src)
        for name in r56.ETFS:
            (t / "etf" / f"{name}.json").symlink_to(r56.DATA56 / f"{name}.json")
        c = context(t, first, month_end(hi))
        live = all_parts(c, t)
        live["etf_switching"] = part_etf(etf_data(t), 1.0, month_end(hi), first)
    research = r62.build()
    out: dict[str, Any] = {"months": [lo, hi], "parts": {}}
    for k in PARTS:
        ms = [m for m in sorted(research[k]) if lo <= m <= hi]
        diff = [live[k].get(m, math.nan) - research[k][m] for m in ms]
        out["parts"][k] = {
            "months": len(ms),
            "missing_live": sum(1 for m in ms if m not in live[k]),
            "max_abs_diff": float(np.nanmax(np.abs(diff))) if ms else math.nan,
            "mean_research": float(np.mean([research[k][m] for m in ms])) if ms else math.nan,
            "mean_live": float(np.nanmean([live[k].get(m, math.nan) for m in ms])) if ms else math.nan,
            "by_month": {str(m): [round(research[k][m], 6), round(live[k].get(m, math.nan), 6)] for m in ms},
        }
    return out


def main(stage: str) -> None:
    if stage == "fetch":
        print(fetch())
    elif stage == "update":
        print(update())
    elif stage == "daily":
        print(fetch())
        print(update())
    elif stage == "replay":
        res = replay()
        save(ROOT / "results" / "round62" / "paper_replay.json", res)
        for k, v in res["parts"].items():
            print(k, {q: v[q] for q in ("months", "missing_live", "max_abs_diff", "mean_research", "mean_live")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
