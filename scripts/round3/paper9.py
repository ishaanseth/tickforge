"""Paper record for round 9's Nifty weekly hedged straddle (docs/paper62.md, "Round 9's Nifty weekly straddle").

Round 9 ran round 7's frozen rule, with no fit and no changes, on Nifty's weekly options: sell the at-the-money
straddle at the close after each weekly expiry, hedge its direction at every close with Nifty futures, and hold it to
the next expiry. On February 2019 to December 2026 it earned 3.4% a year of notional (p 0.0033), up in all 8 years,
short of the bar its tests set. Those years have been looked at, so under docs/METHOD.md rule 3 only new years can
show whether it holds. This keeps its forward record from January 2027 with no money in, on the F&O files paper62.py
downloads and Yahoo's daily index closes, with round 9's code unchanged.

Writes paper/round9/ledger.csv (one row per weekly period), summary.json and README.md.

Usage: python paper9.py update | daily | replay
"""

from __future__ import annotations

import csv
import io
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

import numpy as np
import paper62
import r9
from r3common import ROOT, save, summarise
from r5common import CHART_URL, TICKERS, build
from r9 import Ctx9, Test9

OUT_P = ROOT / "paper" / "round9"
PAPER_START = 20270101  # the first expiry counted
YAHOO = "yahoo5"


def fetch_index(data_dir: Path = paper62.DATA_P) -> list[str]:
    """Yahoo's daily history for round 5's five series (round 5's own build reads all five)."""
    out = data_dir / YAHOO
    out.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    got = []
    for name, t in TICKERS.items():
        body = paper62._get(CHART_URL.format(t=urllib.parse.quote(t), now=now))
        if body.startswith(b"{"):
            (out / f"{name}.json").write_bytes(body)
            got.append(name)
        time.sleep(1)
    return got


def context(fo_dir: Path, yahoo_dir: Path) -> Ctx9:
    nifty = build("nifty", yahoo_dir)
    book = {}
    for path in sorted(fo_dir.glob("*.zip")):
        book[int(path.stem)] = r9.read_fo(path)
    return Ctx9({"NIFTY": nifty}, book)


def periods(c: Ctx9, lo: int, hi: int = 99991231) -> list[tuple[int, float]]:
    """(expiry date, return per rupee of notional) for each weekly period priced in [lo, hi]."""
    t = Test9("NIFTY", True, lo, hi)
    m = c.mkt["NIFTY"]
    out = []
    for p in r9.periods_for(c, t):
        x = r9.hedged_straddle9(m, "NIFTY", c.book.get(int(m.dates[p.entry]), {}).get("NIFTY"), p)
        if x is not None:
            out.append((p.expiry_date, x))
    return out


def update(data_dir: Path = paper62.DATA_P, out_dir: Path = OUT_P) -> dict[str, Any]:
    c = context(data_dir / "fo", data_dir / YAHOO)
    rows = periods(c, PAPER_START)
    out_dir.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["expiry", "return_on_notional", "growth"])
    g = 1.0
    for e, x in rows:
        g *= 1.0 + x
        w.writerow([e, f"{x:.6f}", f"{g:.6f}"])
    (out_dir / "ledger.csv").write_text(buf.getvalue())
    as_of = max(c.book) if c.book else 0
    by_month: dict[int, float] = {}
    for e, x in rows:
        by_month[e // 100] = by_month.get(e // 100, 0.0) + x
    months = np.array(sorted(by_month), dtype=np.int64)
    mx = np.array([by_month[k] for k in months.tolist()])
    summary: dict[str, Any] = {"as_of": as_of, "weeks": len(rows), "first_expiry": PAPER_START}
    if rows:
        summary.update({"total_return": g - 1.0, "weeks_up": sum(1 for _, x in rows if x > 0)})
        if len(months) >= 2:
            s = summarise(months, mx)
            summary.update({k: s[k] for k in ("ann_return", "sharpe", "p_one_sided")})
    save(out_dir / "summary.json", summary)
    lines = [
        "# Round 9 paper record: the Nifty weekly hedged straddle",
        "",
        "Written by `scripts/round3/paper9.py`; do not edit by hand. No money is traded. Round 7's frozen rule on "
        "Nifty's weekly options: sell the at-the-money straddle at the close after each weekly expiry, hedge it at "
        "every close with Nifty futures, hold to the next expiry. Returns are per rupee of notional, after costs. On "
        "February 2019 to December 2026 it earned 3.4% a year that way, up in all 8 years, short of the bar.",
        "",
        f"Data through {as_of}. Weeks finished: {len(rows)}.",
        "",
    ]
    if rows:
        lines += ["| Expiry | Return on notional |", "|---|---:|"]
        lines += [f"| {e} | {paper62.pct(x)} |" for e, x in rows]
    else:
        lines.append("No week has finished yet.")
    (out_dir / "README.md").write_text("\n".join(lines) + "\n")
    return {"as_of": as_of, "weeks": len(rows)}


def replay(lo: int = 20250101, hi: int = 20261216) -> dict[str, Any]:
    """This script's way, on round 9's own files and index data, against round 9's research run."""
    from r5common import DATA5

    research = r9.load9()
    want = dict(periods(research, lo, hi))
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        fo = Path(tmp)
        for d in research.book:
            src = r9.file_for(d)
            if src is not None and lo - 10000 <= d <= hi:
                (fo / f"{d}.zip").symlink_to(src)
        live = dict(periods(context(fo, DATA5), lo, hi))
    keys = sorted(want)
    diff = [abs(live.get(k, np.nan) - want[k]) for k in keys]
    return {"expiries": [lo, hi], "weeks": len(keys), "missing_live": sum(k not in live for k in keys),
            "max_abs_diff": float(np.nanmax(diff)) if diff else 0.0,
            "mean_research": float(np.mean(list(want.values()))) if want else 0.0}  # fmt: skip


def main(stage: str) -> None:
    if stage == "update":
        print(update())
    elif stage == "daily":
        print(fetch_index())
        print(update())
    elif stage == "replay":
        res = replay()
        save(ROOT / "results" / "round9" / "paper_replay.json", res)
        print(res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
