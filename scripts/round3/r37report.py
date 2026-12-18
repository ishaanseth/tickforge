"""Table for round 37 (docs/round37_plan.md).

    python scripts/round3/r37report.py

Reads results/round37/index_deletions_fit.json, gross.json and data_check.json; writes results/round37/report.md
and refreshes the table between the `<!-- begin:round37 -->` and `<!-- end:round37 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r37 import ALPHA37, N_TESTS37, OUT37

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT37 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("index_deletions_fit.json")
    gross = {g["hold"]: g for g in read("gross.json")}
    check = read("data_check.json")
    tested = read("index_deletions_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in fit["grid"]:
        g = gross[r["hold"]]
        rows.append(
            f"| 101. Buy the deletions | Hold {r['hold']} days | "
            f"{pct(r['ann_return'])} | {pct(g['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (2009 to 2016), round 8's share prices and costs: buy each share dropped from the Nifty 50 at "
        "the close where index funds sell it and sell it 10 or 20 trading days later, against a short Nifty position "
        f"of the same value ({check['fit']['placed']} deletions in the fit years), flat between deletions, beyond "
        "Nifty. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if tested:
        note += "A setting qualified and was tested once on 2017 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 37 ran nothing from 2017; the bar there would have been "
            f"p below 0.05 / {N_TESTS37} = {ALPHA37:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT37 / "report.md").write_text("# Round 37 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round37 -->.*?<!-- end:round37 -->",
        lambda _: f"<!-- begin:round37 -->\n{body}\n<!-- end:round37 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
