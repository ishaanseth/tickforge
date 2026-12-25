"""Round 275: Sovereign Gold Bonds bought at a discount before RBI redeems them (docs/round275_plan.md).

India idea 380. The bond is measured against a Gold BeES holding of the same gold content.

Usage: python r275.py rbi | scan | check | fit | gross | test | describe
"""

from __future__ import annotations

import csv
import html
import io
import json
import pickle
import re
import sys
import zipfile
from datetime import date, timedelta
from typing import Any

import numpy as np
from pit import judge
from r3common import ROOT, monthly, save, summarise

OUT275 = ROOT / "results" / "round275"
RBI_DIR = ROOT / "data" / "india" / "rbi275"
CACHE275 = ROOT / "data" / "india" / "sgb275.pkl"
CM = ROOT / "data" / "nsecm" / "cm"
N_TESTS275 = 381  # 379 India tests to round 274, idea 380 here, idea 381 in round 276
ALPHA275 = 0.05 / N_TESTS275
FIT275 = (20201101, 20221231)
TEST275 = (20230101, 20261231)
FIRST_FILE = 20151101
THETAS = (0.02, 0.03, 0.04)
LEADS = (20, 40)
MIN_EVENTS = 8
MIN_VALUE = 2e5  # Rs 2 lakh traded on the entry day
MAX_SIZE, SIZE_SHARE = 1e6, 0.10
DEADLINE_DAYS, SETTLE_DAYS, MIN_GAP = 10, 3, 7
K_RELEASES = 3
# bond leg: 0.5% slippage, Rs 20 brokerage, exchange and SEBI fees with GST, stamp duty 0.0001%, no STT
SGB_SLIP, SGB_BROKER, SGB_STAMP = 0.005, 20.0, 0.000001
EXCH, SEBI, GST = 0.0000297, 0.000001, 0.18
# Gold BeES leg (gold ETF, no STT): 0.1% slippage, 0.03% brokerage, fees with GST, stamp duty 0.015% on the buy
ETF_SLIP, ETF_BROKER, ETF_STAMP = 0.001, 0.0003, 0.00015
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"]  # fmt: skip
# tranche names of the six early releases that give no issue date (plan, Data)
EARLY_ISSUE = {
    51087: ["2016-02-08"],
    51329: ["2016-03-29"],
    51639: ["2015-11-30"],
    52002: ["2016-08-05", "2016-02-08"],
    53226: ["2016-08-05"],
    53234: ["2016-02-08"],
}
# issue-price releases whose titles do not name the tranche in the usual way
EARLY_TRANCHE = {35380: (2015, 1), 35997: (2015, 2), 36412: (2015, 3)}
ROMAN = {"I": 1, "V": 5, "X": 10}


def roman(s: str) -> int:
    vals = [ROMAN[c] for c in s]
    return sum(-v if i + 1 < len(vals) and v < vals[i + 1] else v for i, v in enumerate(vals))


def parse_date(s: str) -> date:
    m = re.match(r"([A-Za-z]+)\.?\s+(\d{1,2}),?\s*(\d{4})", s.strip())
    if m is None:
        raise ValueError(s)
    mon = next(i + 1 for i, k in enumerate(MONTHS) if k.startswith(m.group(1).lower()[:3]))
    return date(int(m.group(3)), mon, int(m.group(2)))


def page_text(raw: str) -> str:
    """The release's own text: from its 'Date :' line to the archive menu that follows it."""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S | re.I)
    t = re.sub(r"</t[dh]>", " | ", t, flags=re.I)
    t = re.sub(r"</tr>|<br\s*/?>|</p>", "\n", t, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " ", t))
    s = re.sub(r"[ \t\xa0]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    i = s.find("Date :")
    j = s.find("All Months", i)
    return s[i:j] if i >= 0 else ""


def scheme_key(label: str, series: str) -> tuple[int, int]:
    """(scheme year, series number) of a tranche named like '2017-18' + 'VI', or the 2015-16 names."""
    n = roman(series) if series else 1
    if "-" not in label:
        return (2015, 1) if label == "2015" else (2015, 1 + n)  # 2015-I; 2016-I and 2016-II
    return int(label[:4]), n


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(y, m, day)
        except ValueError:
            continue
    raise ValueError(d)


def parse_release(prid: int, rdate: date, title: str, text: str) -> dict[str, Any]:
    """Kind, prices, issue dates, window type and tranche names of one RBI release."""
    tl = title.lower()
    if "calendar" in tl:
        kind = "calendar"
    elif "redemption" in tl and "price" in tl:
        kind = "final" if tl.startswith("final") else "premature"
    elif re.search(r"works out to|nominal value|issue price", text + title, re.I) and re.search(
        r"per gram", text + title, re.I
    ):
        kind = "issue"
    else:
        kind = "other"
    prices = [int(x.replace(",", "")) for x in re.findall(r"(?:₹|Rs\.?)\s?([\d,]{4,7})\s*/", text)]
    if not prices:
        prices = [int(x.replace(",", "")) for x in re.findall(r"(?:₹|Rs\.?)\s?([\d,]{4,7})", title + " " + text)]
    issues = [str(parse_date(x)) for x in re.findall(r"Issue date\s*([A-Za-z]+ \d{1,2}, ?\d{4})", text)]
    if kind in ("premature", "final") and not issues:
        issues = EARLY_ISSUE.get(prid, [])
    named: dict[str, list[int]] = {}
    pat = (
        r"SGB\s*(\d{4}\s*(?:-\s*\d{2})?)[ ,]*(?:-\s*)?(?:[Ss]eries|Tranche)?[- ]*([IVX]+)?\s*[-–]+\s*"
        r"Issue date\s+([A-Za-z]+ \d{1,2}, ?\d{4})"
    )
    for m in re.finditer(pat, text):
        named[str(parse_date(m.group(3)))] = list(scheme_key(m.group(1).replace(" ", ""), m.group(2) or ""))
    if kind == "calendar":
        row = r"\n\s*(\d{4}(?:-\d{2})?)(?:[ -]*(?:Series|Tranche)?\s*([IVX]+))?\s*\|\s*([A-Za-z]+ \d{1,2}, ?\d{4})"
        for m in re.finditer(row, text):
            named[str(parse_date(m.group(3)))] = list(scheme_key(m.group(1), m.group(2) or ""))
    tranche = None
    if kind == "issue":
        if prid in EARLY_TRANCHE:
            tranche = list(EARLY_TRANCHE[prid])
        else:
            mt = re.search(r"(20\d\d)\s*-\s*(\d\d)\W+?Series\s*-?\s*([IVX]+)", title)
            if mt:
                tranche = [int(mt.group(1)), roman(mt.group(3))]
        if tranche is None:
            kind = "other"  # a scheme announcement, not one tranche's price
    st = re.search(r"closing (?:gold )?price (?:of gold )?for (?:the )?([^\n]{5,160})", text)
    deadlines = []
    if kind == "calendar":
        d = r"([A-Za-z]+ \d{1,2}, ?\d{4})"
        for m in re.finditer(rf"\|\s*{d}\s*\|\s*{d}\s*\|\s*{d}\s*\|\s*{d}\s*\|", text):
            deadlines.append([str(parse_date(m.group(i))) for i in range(1, 5)])
    return {"prid": prid, "date": str(rdate), "kind": kind, "title": title, "price": prices[0] if prices else None,
            "issue_dates": issues, "week": re.search(r"three (?:business|working) days", text) is None,
            "tranche": tranche,
            "named": named, "calendar_rows": deadlines,
            "stated_window": re.sub(r"^(.*\d{4}).*$", r"\1", st.group(1)) if st and re.search(r"\d{4}", st.group(1))
            else None}  # fmt: skip


def rbi() -> dict[str, Any]:
    """Parse the saved RBI pages into the release table (results/round275/rbi_sgb.json)."""
    index = json.loads((RBI_DIR / "index.json").read_text())
    rels = []
    for r in index:
        p = RBI_DIR / "pr" / f"{r['prid']}.html"
        if not p.exists():
            continue
        text = page_text(p.read_text(encoding="utf-8", errors="replace"))
        rels.append(parse_release(int(r["prid"]), parse_date(r["date"]), r["title"], text))
    names: dict[str, list[int]] = {}
    for r in sorted(rels, key=lambda q: q["date"]):
        names.update(r["named"])
    nominal = {
        f"{r['tranche'][0]}-{r['tranche'][1]}": r["price"] for r in rels if r["kind"] == "issue" and r["tranche"]
    }
    out = {"source": "Reserve Bank of India press releases (rbi.org.in)", "tranches": names, "nominal": nominal,
           "releases": [{k: v for k, v in r.items() if k != "named"} for r in rels]}  # fmt: skip
    save(OUT275 / "rbi_sgb.json", out)
    return out


def bhav_rows(text: str) -> list[tuple[str, str, str, float, float, float]]:
    """(symbol, series, ISIN, close, traded quantity, traded value) of the GB lines and GOLDBEES of one file."""
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows)]
    ix = {h: i for i, h in enumerate(head)}
    if "TckrSymb" in ix:
        keys = ("TckrSymb", "SctySrs", "ISIN", "ClsPric", "TtlTradgVol", "TtlTrfVal")
    else:
        keys = ("SYMBOL", "SERIES", "ISIN", "CLOSE", "TOTTRDQTY", "TOTTRDVAL")
    out = []
    for r in rows:
        if len(r) <= max(ix[k] for k in keys):
            continue
        g = [r[ix[k]].strip() for k in keys]
        if g[1] == "GB" or (g[0] == "GOLDBEES" and g[1] == "EQ"):
            try:
                out.append((g[0], g[1], g[2], float(g[3]), float(g[4]), float(g[5])))
            except ValueError:
                continue
    return out


def scan() -> dict[str, Any]:
    """Every GB line and GOLDBEES from November 2015 on: per ISIN close, traded quantity and value by day."""
    files = sorted(f for f in CM.glob("*.zip") if int(f.stem) >= FIRST_FILE)
    dates = np.array([int(f.stem) for f in files])
    n = len(dates)
    bonds: dict[str, dict[str, np.ndarray]] = {}
    gold = {k: np.full(n, np.nan) for k in ("c", "q", "v")}
    names: dict[str, set[str]] = {}
    for i, f in enumerate(files):
        with zipfile.ZipFile(f) as z:
            rows = bhav_rows(z.read(z.namelist()[0]).decode("utf-8", "replace"))
        for sym, series, isin, c, q, v in rows:
            dest = gold if series == "EQ" else bonds.setdefault(isin, {k: np.full(n, np.nan) for k in ("c", "q", "v")})
            dest["c"][i], dest["q"][i], dest["v"][i] = c, q, v
            if series == "GB":
                names.setdefault(isin, set()).add(sym)
    out = {"dates": dates, "bonds": bonds, "gold": gold, "symbols": {k: sorted(v) for k, v in names.items()}}
    with CACHE275.open("wb") as fh:
        pickle.dump(out, fh)
    return out


def to_int(d: date) -> int:
    return d.year * 10000 + d.month * 100 + d.day


def to_date(i: int) -> date:
    return date(i // 10000, i // 100 % 100, i % 100)


def window_days(dates: np.ndarray, rdate: date, week: bool) -> list[int]:
    """File indices of a release's averaging window (plan, Signal)."""
    if week:
        fri = rdate - timedelta(days=(rdate.weekday() - 4) % 7)
        lo, hi = to_int(fri - timedelta(days=4)), to_int(fri)
        return [i for i in range(len(dates)) if lo <= dates[i] <= hi]
    hi = int(np.searchsorted(dates, to_int(rdate), side="right"))
    return list(range(max(hi - 3, 0), hi))


def isin_map(bonds: dict[str, Any]) -> dict[tuple[int, int], str]:
    """(scheme year, series number) -> ISIN: the n-th GB ISIN of that year in ascending order."""
    out: dict[tuple[int, int], str] = {}
    for isin in sorted(bonds):
        if isin.startswith("IN0020") and len(isin) == 12:
            y = 2000 + int(isin[6:8])
            n = sum(1 for k in out if k[0] == y) + 1
            out[(y, n)] = isin
    return out


def events(table: dict[str, Any], data: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(events that map to an NSE bond, events dropped with the reason)."""
    dates = data["dates"]
    imap = isin_map(data["bonds"])
    seen: dict[tuple[str, str], dict[str, Any]] = {}
    dropped = []
    for r in sorted(table["releases"], key=lambda q: (q["date"], q["prid"])):
        if r["kind"] not in ("premature", "final") or r["price"] is None:
            continue
        rd = date.fromisoformat(r["date"])
        for iss in r["issue_dates"]:
            idate = date.fromisoformat(iss)
            cands = [add_months(idate, 6 * k) for k in range(10, 17)]
            dues = [c for c in cands if rd - timedelta(days=5) <= c <= rd + timedelta(days=20)]
            key = table["tranches"].get(iss)
            base = {
                "prid": r["prid"],
                "release": r["date"],
                "issue": iss,
                "price": r["price"],
                "week": r["week"],
                "window": release_window(dates, r),
            }
            if not dues:
                dropped.append({**base, "why": "no coupon date near the release"})
                continue
            if key is None or (key[0], key[1]) not in imap:
                dropped.append({**base, "why": "tranche not matched to an NSE bond"})
                continue
            nominal = table["nominal"].get(f"{key[0]}-{key[1]}")
            rate = 0.0275 if (key[0] == 2015 or (key[0] == 2016 and key[1] <= 2)) else 0.025
            seen[(iss, str(dues[0]))] = {**base, "due": str(dues[0]), "tranche": list(key),
                                        "isin": imap[(key[0], key[1])], "nominal": nominal,
                                        "coupon": rate / 2 * nominal if nominal else 0.0,
                                        "final": r["kind"] == "final"}  # fmt: skip
    cal: dict[tuple[str, str], tuple[str, str]] = {}
    for r in sorted(table["releases"], key=lambda q: q["date"]):
        for row in r["calendar_rows"]:
            cal[(row[0], row[1])] = (row[3], r["date"])  # a later (revised) calendar replaces an earlier one
    out = []
    for e in seen.values():
        due = date.fromisoformat(e["due"])
        i_r = int(np.searchsorted(dates, to_int(due), side="right")) - 1
        dl = deadline(due, cal.get((e["issue"], e["due"])), dates)
        e["deadline"] = str(dl)
        i_dl = int(np.searchsorted(dates, to_int(dl), side="right")) - 1
        if to_int(due) > dates[-1]:
            dropped.append({**e, "why": "redemption after the last share file"})
            continue
        e.update({"i_r": i_r, "i_last": i_dl - SETTLE_DAYS, "day_r": int(dates[i_r])})
        out.append(e)
    return sorted(out, key=lambda q: q["day_r"]), dropped


def deadline(due: date, row: tuple[str, str] | None, dates: np.ndarray) -> date:
    """Last day to lodge the request: the calendar's date if published by the fallback last entry day and at least
    7 days before the coupon date, otherwise ten calendar days before it (plan, amendment before the fit)."""
    fallback = due - timedelta(days=DEADLINE_DAYS)
    if row is None:
        return fallback
    to, published = date.fromisoformat(row[0]), date.fromisoformat(row[1])
    i_fb = int(np.searchsorted(dates, to_int(fallback), side="right")) - 1 - SETTLE_DAYS
    if (due - to).days >= MIN_GAP and to_int(published) <= dates[max(i_fb, 0)]:
        return to
    return fallback


def gold_factor(table: dict[str, Any], data: dict[str, Any]) -> np.ndarray:
    """k_t per file day: mean of k_j over the three latest releases dated before day t (plan, Signal)."""
    dates, gc = data["dates"], data["gold"]["c"]
    ks = []
    for r in table["releases"]:
        if r["kind"] not in ("premature", "final", "issue") or not r["price"]:
            continue
        w = release_window(dates, r)
        g = gc[w] if w else np.array([np.nan])
        if len(w) and np.all(np.isfinite(g)):
            ks.append((to_int(date.fromisoformat(r["date"])), r["price"] / float(g.mean())))
    ks.sort()
    kd = np.array([a for a, _ in ks])
    kv = np.array([b for _, b in ks])
    out = np.full(len(dates), np.nan)
    for i, d in enumerate(dates):
        j = int(np.searchsorted(kd, d, side="left"))  # releases dated strictly before day t
        if j >= K_RELEASES:
            out[i] = kv[j - K_RELEASES : j].mean()
    return out


def discount(e: dict[str, Any], data: dict[str, Any], k: np.ndarray) -> np.ndarray:
    b = data["bonds"][e["isin"]]
    with np.errstate(invalid="ignore", divide="ignore"):
        d = 1.0 - b["c"] / (k * data["gold"]["c"])
    return np.where(b["q"] > 0, d, np.nan)


def entry_day(e: dict[str, Any], data: dict[str, Any], disc: np.ndarray, theta: float, lead: int) -> int | None:
    v = data["bonds"][e["isin"]]["v"]
    for i in range(max(e["i_r"] - lead, 1), e["i_last"] + 1):
        if disc[i - 1] >= theta and v[i] >= MIN_VALUE and data["gold"]["v"][i] > 0:
            return i
    return None


def bond_costs(size: float, scale: float) -> float:
    return scale * (size * (SGB_SLIP + SGB_STAMP + (EXCH + SEBI) * (1 + GST)) + SGB_BROKER * (1 + GST))


def etf_side(notional: float, buy: bool, scale: float) -> float:
    fees = (ETF_BROKER + EXCH + SEBI) * (1 + GST)
    return scale * notional * (ETF_SLIP + fees + (ETF_STAMP if buy else 0.0))


def trade(e: dict[str, Any], data: dict[str, Any], k: np.ndarray, i_e: int, scale: float,
          gross: bool) -> tuple[np.ndarray, float, dict[str, Any]]:  # fmt: skip
    """Daily rupee P&L over [i_e, i_r] of one hedged position, its capital and a summary."""
    b, g = data["bonds"][e["isin"]], data["gold"]
    i_r = e["i_r"]
    vw = b["v"][i_e] / b["q"][i_e]
    gvw = g["v"] / g["q"]
    size = min(MAX_SIZE, SIZE_SHARE * b["v"][i_e])
    q = size / vw
    win = [w for w in e["window"] if i_e < w <= i_r]  # window days after the entry day (plan, amendment)
    h = q * k[i_e - 1] if win else 0.0  # a price struck before the entry carries no gold risk: no hedge
    pnl = np.zeros(i_r - i_e + 1)
    last_b, last_g, left = vw, gvw[i_e], h
    for j, i in enumerate(range(i_e, i_r + 1)):
        if i == i_r:
            p = q * (e["price"] + e["coupon"] - last_b)
        else:
            mark = b["c"][i] if b["q"][i] > 0 and np.isfinite(b["c"][i]) else last_b
            p, last_b = q * (mark - last_b), mark
        gc = g["c"][i] if np.isfinite(g["c"][i]) else last_g
        if i in win:
            part = h / len(win)
            p -= part * (gvw[i] - last_g) + (left - part) * (gc - last_g)
            if not gross:
                p -= etf_side(part * gvw[i], True, scale)
            left -= part
        else:
            p -= left * (gc - last_g)
        last_g = gc
        pnl[j] = p
    if not gross:
        pnl[0] -= bond_costs(size, scale) + etf_side(h * gvw[i_e], False, scale)
    info = {"isin": e["isin"], "due": e["due"], "entry": int(data["dates"][i_e]), "size": size,
            "discount_signal": float(1 - b["c"][i_e - 1] / (k[i_e - 1] * g["c"][i_e - 1])),
            "paid_vs_rbi": float(vw / e["price"] - 1), "return": float(pnl.sum() / size)}  # fmt: skip
    return pnl, size, info


class Data:
    def __init__(self) -> None:
        self.table = json.loads((OUT275 / "rbi_sgb.json").read_text())
        with CACHE275.open("rb") as fh:
            self.data = pickle.load(fh)  # noqa: S301 (this round's own cache)
        self.dates = self.data["dates"]
        self.k = gold_factor(self.table, self.data)
        self.events, self.dropped = events(self.table, self.data)
        self.disc = {(e["isin"], e["due"]): discount(e, self.data, self.k) for e in self.events}

    def run(self, theta: float, lead: int, scale: float = 1.0,
            gross: bool = False) -> tuple[np.ndarray, list[dict[str, Any]]]:  # fmt: skip
        """(daily book return on capital deployed, trades)."""
        n = len(self.dates)
        pnl, cap = np.zeros(n), np.zeros(n)
        trades = []
        for e in self.events:
            i_e = entry_day(e, self.data, self.disc[(e["isin"], e["due"])], theta, lead)
            if i_e is None:
                continue
            p, size, info = trade(e, self.data, self.k, i_e, scale, gross)
            pnl[i_e : e["i_r"] + 1] += p
            cap[i_e : e["i_r"] + 1] += size
            trades.append(info)
        return np.where(cap > 0, pnl / np.maximum(cap, 1.0), 0.0), trades


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def in_win(day: int, win: tuple[int, int]) -> bool:
    return win[0] <= day <= win[1]


def check(d: Data) -> dict[str, Any]:
    """The data check of the plan."""
    dates, bonds = d.dates, d.data["bonds"]
    imap = isin_map(bonds)
    tranche_ok, bad = 0, []
    for key, iss in ((tuple(v), k) for k, v in d.table["tranches"].items()):
        isin = imap.get(key)
        if isin is None:
            continue
        first = int(dates[np.argmax(np.isfinite(bonds[isin]["c"]))])
        ok = first >= to_int(date.fromisoformat(iss)) or first == dates[0]
        tranche_ok += ok
        if not ok:
            bad.append({"tranche": key, "isin": isin, "issue": iss, "first_trade": first})
    cal_rows = [row for r in d.table["releases"] for row in r["calendar_rows"]]
    cal_bad = [row for row in cal_rows
               if date.fromisoformat(row[3]) != date.fromisoformat(row[1]) - timedelta(days=DEADLINE_DAYS)]  # fmt: skip
    gc = d.data["gold"]["c"][dates >= 20200101]
    jumps = int(np.nansum(np.abs(np.diff(np.log(gc))) > np.log(1.2)))
    fit_ev = [e for e in d.events if in_win(e["day_r"], FIT275)]
    usable = []
    for e in fit_ev:
        disc, v = d.disc[(e["isin"], e["due"])], bonds[e["isin"]]["v"]
        days = [i for i in range(max(e["i_r"] - 40, 1), e["i_last"] + 1)
                if np.isfinite(disc[i - 1]) and v[i] >= MIN_VALUE]  # fmt: skip
        usable.append(bool(days))
    k_ok = float(np.isfinite(d.k[(dates >= FIT275[0]) & (dates <= TEST275[1])]).mean())
    res: dict[str, Any] = {
        "events_all": len(d.events),
        "events_fit": len(fit_ev),
        "events_test": sum(in_win(e["day_r"], TEST275) for e in d.events),
        "fit_events_with_reading_and_trade": int(sum(usable)),
        "dropped": [{k: x[k] for k in ("prid", "issue", "why")} for x in d.dropped],
        "tranches_checked": int(tranche_ok),
        "tranches_first_trade_before_issue": bad,
        "series_names_disagree": series_name_check(d),
        "calendar_rows": len(cal_rows),
        "calendar_rows_not_ten_days": cal_bad,
        "events_with_calendar_deadline": sum(
            e["deadline"] != str(date.fromisoformat(e["due"]) - timedelta(days=10)) for e in d.events
        ),
        "averaging_windows": window_check(d),
        "goldbees_jumps_over_20pct": jumps,
        "days_with_gold_factor": k_ok,
    }
    res["ok"] = bool(res["fit_events_with_reading_and_trade"] >= MIN_EVENTS and not bad and jumps == 0
                     and not res["series_names_disagree"])  # fmt: skip
    return res


def stated_days(snippet: str) -> list[int]:
    """Days named in a release's 'price for the week November 21-25, 2022' style phrase, ranges filled in; each
    day takes the next year written after it."""
    toks = re.findall(r"[A-Za-z]{2,}|\d{4}|\d{1,2}|[-–]", snippet)
    days: list[date] = []
    pending: list[tuple[int, int, bool]] = []
    mon, dash = 0, False
    for t in toks:
        if t.lower() == "to" or t in "-–":
            dash = True
        elif t.isalpha():
            hit = [i + 1 for i, k in enumerate(MONTHS) if k.startswith(t.lower()[:3])]
            mon = hit[0] if hit else mon
        elif len(t) == 4:
            for m, dd, ranged in pending:
                d = date(int(t), m, dd)
                cur = days[-1] + timedelta(days=1) if ranged and days else d
                while cur < d:
                    days.append(cur)
                    cur += timedelta(days=1)
                days.append(d)
            pending = []
        elif mon:
            pending.append((mon, int(t), dash))
            dash = False
    return [to_int(d) for d in days]


def release_window(dates: np.ndarray, r: dict[str, Any]) -> list[int]:
    """File indices of a release's averaging window: the NSE days among the days it states, else the rule."""
    if r.get("stated_window"):
        said = set(stated_days(r["stated_window"]))
        got = [i for i in range(len(dates)) if int(dates[i]) in said]
        if got:
            return got
    return window_days(dates, date.fromisoformat(r["date"]), r["week"])


def window_check(d: Data) -> dict[str, Any]:
    """Averaging windows computed from the release date against the days each release states (plan, Signal)."""
    bad, n = [], 0
    for r in d.table["releases"]:
        if r["kind"] not in ("premature", "final") or not r["stated_window"]:
            continue
        n += 1
        got = {int(d.dates[i]) for i in window_days(d.dates, date.fromisoformat(r["date"]), r["week"])}
        said = set(stated_days(r["stated_window"]))
        if not got or not got <= said:
            bad.append({"prid": r["prid"], "computed": sorted(got), "stated": r["stated_window"]})
    return {"releases_with_stated_days": n, "rule_not_inside_stated": bad, "used": "stated days where they parse"}


def series_name_check(d: Data) -> list[dict[str, Any]]:
    """Mapped bonds whose NSE name carries a series number other than the tranche's."""
    out = []
    for (y, n), isin in isin_map(d.data["bonds"]).items():
        found = {roman(x) for x in re.findall(r"SR-\s*([IVX]+)", " ".join(d.data["symbols"].get(isin, [])))}
        found |= {roman(x) for x in re.findall(r"^SGB[A-Z]+\d+([IVX]+)$", " ".join(d.data["symbols"].get(isin, [])))}
        if found and n not in found and y >= 2017:
            out.append({"tranche": [y, n], "isin": isin, "symbols": d.data["symbols"].get(isin, [])})
    return out


def trade_means(tr: list[dict[str, Any]]) -> dict[str, float | None]:
    keys = (("mean_trade_return", "return"), ("mean_discount_at_signal", "discount_signal"),
            ("mean_paid_vs_rbi", "paid_vs_rbi"))  # fmt: skip
    return {a: (float(np.mean([t[b] for t in tr])) if tr else None) for a, b in keys}


def fit_rows(d: Data, gross: bool = False) -> list[dict[str, Any]]:
    rows = []
    for theta in THETAS:
        for lead in LEADS:
            days, trades = d.run(theta, lead, gross=gross)
            s = summarise(*monthly(d.dates, days, *FIT275))
            ft = [t for t in trades if in_win(t["entry"], FIT275)]
            rows.append({"theta": theta, "lead": lead, **s, "qualifies": qualifies(s), "trades": len(ft),
                         **trade_means(ft)})  # fmt: skip
            print("gross" if gross else "fit", theta, lead, round(s["ann_return"], 4), round(s["t_nw"], 2),
                  s["years_up"], s["years"], len(ft))  # fmt: skip
    return rows


def main(stage: str) -> None:
    OUT275.mkdir(parents=True, exist_ok=True)
    if stage == "rbi":
        t = rbi()
        kinds = [r["kind"] for r in t["releases"]]
        print({k: kinds.count(k) for k in set(kinds)}, len(t["tranches"]), "tranches", len(t["nominal"]), "nominal")
        return
    if stage == "scan":
        out = scan()
        print(len(out["dates"]), "days,", len(out["bonds"]), "bonds")
        return
    d = Data()
    if stage == "check":
        res = check(d)
        save(OUT275 / "data_check.json", res)
        print({k: v for k, v in res.items() if k != "dropped"})
        return
    if not json.loads((OUT275 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed: nothing is fitted")
    if stage == "fit":
        rows = fit_rows(d)
        save(OUT275 / "fit.json", rows)
        best = max((q for q in rows if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
        frozen = None if best is None else {"theta": best["theta"], "lead": best["lead"]}
        save(OUT275 / "frozen.json", {"frozen": frozen})
        print(frozen)
    elif stage == "gross":
        rows = [{"theta": q["theta"], "lead": q["lead"], "ann_return_before_costs": q["ann_return"], "t_nw": q["t_nw"],
                 "years_up": q["years_up"]} for q in fit_rows(d, gross=True)]  # fmt: skip
        save(OUT275 / "gross.json", rows)
    elif stage == "test":
        frozen = json.loads((OUT275 / "frozen.json").read_text())["frozen"]
        if frozen is None:
            raise SystemExit("nothing frozen: no test")
        th, ld = frozen["theta"], frozen["lead"]
        days, trades = d.run(th, ld)
        m, x = monthly(d.dates, days, *TEST275)
        _, x15 = monthly(d.dates, d.run(th, ld, 1.5)[0], *TEST275)
        _, x2 = monthly(d.dates, d.run(th, ld, 2.0)[0], *TEST275)
        _, xg = monthly(d.dates, d.run(th, ld, gross=True)[0], *TEST275)
        v = judge(m, x, x15, ALPHA275)
        half = len(m) // 2
        v["costs_x2"] = {k: summarise(m, x2)[k] for k in ("ann_return", "p_one_sided")}
        v["before_costs"] = {k: summarise(m, xg)[k] for k in ("ann_return", "t_nw")}
        v["halves"] = [{k: summarise(m[a:b], x[a:b])[k] for k in ("ann_return", "t_nw")}
                       for a, b in ((0, half), (half, len(m)))]  # fmt: skip
        tt = [t for t in trades if in_win(t["entry"], TEST275)]
        v["trades"] = len(tt)
        v.update(trade_means(tt))
        mon = [[int(a), float(b)] for a, b in zip(m, x, strict=True)]
        save(
            OUT275 / "test_sgb_discount.json", {"idea": "sgb_discount", **frozen, **v, "trade_list": tt, "monthly": mon}
        )
        print({k: v[k] for k in ("ann_return", "t_nw", "p_one_sided", "p_bootstrap", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
