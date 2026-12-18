"""Table for round 36 (docs/round36_plan.md).

    python scripts/round3/r36report.py

Reads results/round36/into_the_ban_fit.json, gross.json and data_check.json; writes results/round36/report.md
and refreshes the table between the `<!-- begin:round36 -->` and `<!-- end:round36 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r36 import ALPHA36, N_TESTS36, OUT36

README = ROOT / "README.md"
FILTERS = {"all": "every entry", "fell": "only after a fall"}


def read(name: str) -> Any:
    p = OUT36 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("into_the_ban_fit.json")
    gross = {(g["hold"], g["filter"]): g for g in read("gross.json")}
    check = read("data_check.json")
    tested = read("into_the_ban_test.json") is not None
    rows = [
        "| Idea | Setting | Entries | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in fit["grid"]:
        g = gross[(r["hold"], r["filter"])]
        rows.append(
            f"| 100. Buy into the ban | {r['hold']} days, {FILTERS[r['filter']]} | {r['events']} | "
            f"{pct(r['ann_return'])} | {pct(g['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (2009 to 2016), round 8's share prices and costs: buy each share at the close of the first "
        "day it is in NSE's F&O ban and sell it 5 or 10 trading days later, against a short Nifty position of the "
        f"same value ({check['fit']['placed']} ban entries in the fit years), flat between entries, beyond Nifty. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if tested:
        note += "A setting qualified and was tested once on 2017 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 36 ran nothing from 2017; the bar there would have been "
            f"p below 0.05 / {N_TESTS36} = {ALPHA36:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT36 / "report.md").write_text("# Round 36 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round36 -->.*?<!-- end:round36 -->",
        lambda _: f"<!-- begin:round36 -->\n{body}\n<!-- end:round36 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
