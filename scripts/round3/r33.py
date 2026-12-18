"""Round 33: Nifty futures before scheduled US Federal Reserve announcements (docs/round33_plan.md), idea 97.

Round 5's machine, unchanged. Long the Nifty future over the h Indian trading days up to the last one on or
before each scheduled FOMC announcement, flat otherwise.

Usage: python r33.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, save
from r5common import FIT5, LAST_DAY5, PRE5, TEST_START5, Idea, Mkt, build, close_to_close, fit_idea, test_idea, to_date
from r5ideas import grid

OUT33 = ROOT / "results" / "round33"
DATA33 = ROOT / "data" / "fomc"
URL33 = "https://www.federalreserve.gov/monetarypolicy/{name}"
HIST_YEARS = range(1997, 2021)
CALENDAR = "fomccalendars.htm"
N_TESTS33 = 97  # 96 tests in rounds 1 to 32 and the fund test, 1 idea here
ALPHA33 = 0.05 / N_TESTS33
MAX_GAP = 3  # calendar days from the Indian day back from the announcement
MONTHS = {m: i + 1 for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
     "December"])}  # fmt: skip
SHORT = {m[:3]: i for m, i in MONTHS.items()}

HIST_RE = re.compile(
    r"^([A-Z][a-z]+)(?:/([A-Z][a-z]+))? (\d{1,2})(?:-(?:([A-Z][a-z]+) )?(\d{1,2}))? Meeting - (\d{4})$"
)


def pages() -> list[str]:
    return [f"fomchistorical{y}.htm" for y in HIST_YEARS] + [CALENDAR]


def parse_historical(text: str) -> list[int]:
    """Last days of the scheduled meetings on one of the Fed's yearly pages (calls, votes and unscheduled out)."""
    out = []
    for raw in re.findall(r"<h5[^>]*>([^<]+)</h5>", text):
        m = HIST_RE.match(" ".join(html.unescape(raw).split()))
        if m is None:
            continue
        mon, slash, d1, mon2, d2, y = m.groups()
        month = SHORT[(mon2 or (slash if d2 else None) or mon)[:3]]
        out.append(int(y) * 10000 + month * 100 + int(d2 or d1))
    return out


def parse_calendar(text: str) -> list[int]:
    """Last days of the scheduled meetings on the Fed's current calendar page."""
    out = []
    parts = re.split(r"(\d{4}) FOMC Meetings", text)
    for y, block in zip(parts[1::2], parts[2::2], strict=True):
        months = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"fomc-meeting__month[^>]*>(.*?)</div>", block,
                                                                         flags=re.DOTALL)]  # fmt: skip
        days = [x.strip() for x in re.findall(r"fomc-meeting__date[^>]*>([^<]+)<", block)]
        for mon, day in zip(months, days, strict=True):
            if "(" in day:  # notation votes, unscheduled meetings
                continue
            last_mon = mon.split("/")[-1].strip()
            month = MONTHS.get(last_mon) or SHORT[last_mon[:3]]
            out.append(int(y) * 10000 + month * 100 + int(day.rstrip("*").split("-")[-1]))
    return out


def announcements(data_dir: Path = DATA33) -> list[int]:
    out: set[int] = set()
    for y in HIST_YEARS:
        out.update(parse_historical((data_dir / f"fomchistorical{y}.htm").read_text(errors="replace")))
    out.update(d for d in parse_calendar((data_dir / CALENDAR).read_text(errors="replace")) if d // 10000 > 2020)
    return sorted(out)


def event_days(dates: np.ndarray, ann: list[int]) -> list[int]:
    """For each announcement, the index of the last trading day on or before it, if within MAX_GAP days."""
    out = []
    for a in ann:
        j = int(np.searchsorted(dates, a, "right")) - 1
        if j >= 1 and (to_date(a) - to_date(int(dates[j]))).days <= MAX_GAP:
            out.append(j)
    return out


def positions(dates: np.ndarray, ann: list[int], hold: int) -> np.ndarray:
    """w[t] = 1 when close t-1 to close t is one of the `hold` days ending on an announcement's Indian day."""
    w = np.zeros(len(dates))
    for j in event_days(dates, ann):
        w[max(j - hold + 1, 1) : j + 1] = 1.0
    return w


def make_idea(ann: list[int]) -> Idea:
    def before_fed(m: Mkt, p: Point) -> np.ndarray:
        return close_to_close(m, positions(m.dates, ann, int(p["hold"])))

    return Idea(grid(hold=(1, 2)), before_fed, pre_sample=True, uses_open=False)


def passes33(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA33)


def md5s33(data_dir: Path = DATA33) -> dict[str, str]:
    return {n: hashlib.md5((data_dir / n).read_bytes()).hexdigest() for n in pages()}  # noqa: S324


def download(data_dir: Path = DATA33) -> None:
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    for name in pages():
        req = urllib.request.Request(URL33.format(name=name), headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            (data_dir / name).write_bytes(resp.read())
        time.sleep(0.3)
    save(OUT33 / "source_md5.json", md5s33(data_dir))


def check33(ann: list[int], nifty: Mkt, sensex: Mkt) -> dict[str, Any]:
    per_year: dict[str, int] = {}
    for a in ann:
        per_year[str(a // 10000)] = per_year.get(str(a // 10000), 0) + 1
    bad_years = [y for y, n in per_year.items() if 1998 <= int(y) <= 2025 and not 7 <= n <= 9]

    def mapped(m: Mkt, lo: int, hi: int) -> dict[str, Any]:
        inside = [a for a in ann if lo <= a <= hi]
        js = event_days(m.dates, inside)
        gaps = [(to_date(a) - to_date(int(m.dates[j]))).days for a, j in zip(inside, js, strict=False)]
        return {"announcements": len(inside), "mapped": len(js), "unmapped_share": 1 - len(js) / max(len(inside), 1),
                "same_day_share": float(np.mean([g == 0 for g in gaps])) if gaps else 0.0}  # fmt: skip

    hi = int(nifty.dates[-1])
    windows = {"pre_sample_sensex": mapped(sensex, *PRE5), "fit": mapped(nifty, *FIT5),
               "test": mapped(nifty, TEST_START5, hi)}  # fmt: skip
    ok = not bad_years and all(windows[k]["unmapped_share"] <= 0.05 for k in ("fit", "test"))
    return {"per_year": per_year, "bad_years": bad_years, **windows, "first": ann[0], "last": ann[-1],
            "passes_plan_check": ok}  # fmt: skip


def main(stage: str) -> None:
    OUT33.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        return
    ann = [a for a in announcements() if a <= LAST_DAY5]
    nifty, sensex = build("nifty"), build("sensex")
    idea = make_idea(ann)
    if stage == "check":
        out = check33(ann, nifty, sensex)
        save(OUT33 / "data_check.json", out)
        save(OUT33 / "source_md5.json", md5s33())
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        out = fit_idea("before_fed", idea, nifty, sensex)
        save(OUT33 / "before_fed_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {"hold": fz["hold"], "params": ["hold"], "beta": fz["beta"],
                                          "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT33 / "frozen.json", {"before_fed": frozen})
        for r in out["grid"]:
            pre = r.get("pre_sample", {}).get("ann_return", float("nan"))
            print(r["hold"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 3), round(pre, 4), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # fit years with no costs, a description only
        out = fit_idea("before_fed", idea, replace(nifty, cost_scale=0.0), replace(sensex, cost_scale=0.0))
        rows = [{"hold": r["hold"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                for r in out["grid"]]  # fmt: skip
        save(OUT33 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT33 / "frozen.json").read_text())["before_fed"]
        if rule is None:
            print("nothing frozen")
            return
        out = test_idea("before_fed", idea, rule, nifty)
        out["bar"], out["passes"] = ALPHA33, passes33(out)
        save(OUT33 / "before_fed_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
