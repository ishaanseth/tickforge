"""Round 34: Bank Nifty futures before RBI policy announcements (docs/round34_plan.md), idea 98.

Round 5's machine on Bank Nifty, unchanged. Long the Bank Nifty future over the h Indian trading days ending at
the last close before each RBI policy announcement, flat otherwise.

Usage: python r34.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import time
from dataclasses import replace
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, save
from r5common import FIT5, LAST_DAY5, TEST_START5, Idea, Mkt, build, close_to_close, fit_idea, test_idea, to_date
from r5ideas import grid

OUT34 = ROOT / "results" / "round34"
DATA34 = ROOT / "data" / "rbi"
URL34 = "https://www.rbi.org.in/Scripts/Annualpolicy.aspx"
FY_IDS = range(2008, 2028)  # the page's ids: 2008 is the financial year 2007-08
N_TESTS34 = 98  # 97 tests in rounds 1 to 33 and the fund test, 1 idea here
ALPHA34 = 0.05 / N_TESTS34
MERGE_DAYS = 8
EXCLUDE = ("Minutes", "Schedule", "Macro", "Report", "Committee")


def page(fy: int) -> str:
    return f"rbi_policy_{fy}.htm"


def entries(text: str) -> list[tuple[int, str]]:
    """(yyyymmdd, title) for each dated entry on one of the RBI's yearly policy pages."""
    heads = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", x)).split())
             for x in re.findall(r'<td class="tableheader"><b>(.*?)</b></td>', text, flags=re.DOTALL)]  # fmt: skip
    out = []
    for a, b in pairwise(heads):
        try:
            d = datetime.strptime(a, "%b %d, %Y")
        except ValueError:
            continue
        out.append((d.year * 10000 + d.month * 100 + d.day, b))
    return out


def counts(title: str) -> bool:
    return "Policy" in title and not any(w in title for w in EXCLUDE)


def merge(dates: list[int]) -> list[int]:
    """Dates less than MERGE_DAYS apart are one announcement, dated by the earliest."""
    out: list[int] = []
    for d in sorted(set(dates)):
        if out and (to_date(d) - to_date(out[-1])).days < MERGE_DAYS:
            continue
        out.append(d)
    return out


def announcements(data_dir: Path = DATA34) -> list[int]:
    got = []
    for fy in FY_IDS:
        got += [d for d, t in entries((data_dir / page(fy)).read_text(errors="replace")) if counts(t)]
    return merge(got)


def last_before(dates: np.ndarray, ann: list[int]) -> list[int]:
    """For each announcement, the index of the last trading day strictly before it (none for the first day)."""
    out = []
    for a in ann:
        j = int(np.searchsorted(dates, a, "left")) - 1
        if j >= 1:
            out.append(j)
    return out


def positions(dates: np.ndarray, ann: list[int], hold: int) -> np.ndarray:
    """w[t] = 1 when close t-1 to close t is one of the `hold` days ending at the last close before an announcement."""
    w = np.zeros(len(dates))
    for j in last_before(dates, ann):
        w[max(j - hold + 1, 1) : j + 1] = 1.0
    return w


def make_idea(ann: list[int]) -> Idea:
    def before_rbi(m: Mkt, p: Point) -> np.ndarray:
        return close_to_close(m, positions(m.dates, ann, int(p["hold"])))

    return Idea(grid(hold=(1, 2)), before_rbi, pre_sample=False, uses_open=False)


def passes34(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA34)


def md5s34(data_dir: Path = DATA34) -> dict[str, str]:
    return {page(fy): hashlib.md5((data_dir / page(fy)).read_bytes()).hexdigest() for fy in FY_IDS}  # noqa: S324


def download(data_dir: Path = DATA34) -> None:
    import http.cookiejar
    import urllib.parse
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", "Mozilla/5.0")]
    for fy in FY_IDS:  # the page switches year by posting its own form back with hdnYear set
        first = op.open(URL34, timeout=60).read().decode("utf-8", "replace")
        form = dict(re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', first))
        body = urllib.parse.urlencode({**form, "hdnYear": str(fy), "UsrFontCntr$btn": ""}).encode()
        (data_dir / page(fy)).write_bytes(op.open(URL34, body, timeout=60).read())
        time.sleep(0.5)
    save(OUT34 / "source_md5.json", md5s34(data_dir))


def fiscal(d: int) -> str:
    y = d // 10000 + (1 if d // 100 % 100 >= 4 else 0)
    return f"{y - 1}-{y % 100:02d}"


def check34(ann: list[int], bank: Mkt) -> dict[str, Any]:
    per_fy: dict[str, int] = {}
    for a in ann:
        per_fy[fiscal(a)] = per_fy.get(fiscal(a), 0) + 1
    bad = [fy for fy, n in per_fy.items() if "2007-08" <= fy <= "2025-26" and not 4 <= n <= 10]

    def placed(lo: int, hi: int) -> dict[str, Any]:
        inside = [a for a in ann if lo <= a <= hi]
        js = last_before(bank.dates, inside)
        return {"announcements": len(inside), "placed": len(js), "unplaced_share": 1 - len(js) / max(len(inside), 1)}

    hi = int(bank.dates[-1])
    win = {"fit": placed(*FIT5), "test": placed(TEST_START5, hi)}
    ok = not bad and all(v["unplaced_share"] <= 0.05 for v in win.values())
    return {"per_financial_year": per_fy, "bad_years": bad, **win, "dates": ann, "passes_plan_check": ok}


def main(stage: str) -> None:
    OUT34.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        return
    ann = [a for a in announcements() if a <= LAST_DAY5]
    bank = build("bank")
    idea = make_idea(ann)
    if stage == "check":
        out = check34(ann, bank)
        save(OUT34 / "data_check.json", out)
        save(OUT34 / "source_md5.json", md5s34())
        print(json.dumps({k: v for k, v in out.items() if k != "dates"}, indent=1))
    elif stage == "fit":
        out = fit_idea("before_rbi", idea, bank, bank)
        save(OUT34 / "before_rbi_fit.json", out)
        fz = out["frozen"]
        frozen = None if fz is None else {"hold": fz["hold"], "params": ["hold"], "beta": fz["beta"],
                                          "sharpe": fz["sharpe"], "t_nw": fz["t_nw"]}  # fmt: skip
        save(OUT34 / "frozen.json", {"before_rbi": frozen})
        for r in out["grid"]:
            print(r["hold"], round(r["ann_return"], 4), round(r["t_nw"], 2), r["years_up"], r["years"],
                  round(r["beta"], 3), r["qualifies"])  # fmt: skip
        print("frozen", frozen)
    elif stage == "gross":  # fit years with no costs, a description only
        nb = replace(bank, cost_scale=0.0)
        out = fit_idea("before_rbi", idea, nb, nb)
        rows = [{"hold": r["hold"], "ann_return_before_costs": r["ann_return"], "t_nw": r["t_nw"]}
                for r in out["grid"]]  # fmt: skip
        save(OUT34 / "gross.json", rows)
        print(rows)
    elif stage == "test":
        rule = json.loads((OUT34 / "frozen.json").read_text())["before_rbi"]
        if rule is None:
            print("nothing frozen")
            return
        out = test_idea("before_rbi", idea, rule, bank)
        out["bar"], out["passes"] = ALPHA34, passes34(out)
        save(OUT34 / "before_rbi_test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
