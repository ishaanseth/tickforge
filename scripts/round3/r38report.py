"""Table for round 38 (docs/round38_plan.md).

    python scripts/round3/r38report.py

Reads results/round38/long_losers_fit.json, gross.json and data_check.json; writes results/round38/report.md
and refreshes the table between the `<!-- begin:round38 -->` and `<!-- end:round38 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r38 import ALPHA38, N_TESTS38, OUT38

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT38 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("long_losers_fit.json")
    gross = {g["n"]: g for g in read("gross.json")}
    tested = read("long_losers_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in fit["grid"]:
        g = gross[r["n"]]
        rows.append(
            f"| 102. Long-term losers | N = {r['n']} | "
            f"{pct(r['ann_return'])} | {pct(g['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (November 2010 to 2016, the first month end with three years of share files behind it), "
        "round 8's machine: each month end, buy in equal weights the N of the 200 most traded shares with the worst "
        "return over months t−35 to t−12, against a short Nifty position of the same value, beyond the market. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if tested:
        note += "A setting qualified and was tested once on 2017 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 38 ran nothing from 2017; the bar there would have been "
            f"p below 0.05 / {N_TESTS38} = {ALPHA38:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT38 / "report.md").write_text("# Round 38 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round38 -->.*?<!-- end:round38 -->",
        lambda _: f"<!-- begin:round38 -->\n{body}\n<!-- end:round38 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
