"""Table for round 39 (docs/round39_plan.md).

    python scripts/round3/r39report.py

Reads results/round39/long_winners_fit.json, gross.json and data_check.json; writes results/round39/report.md
and refreshes the table between the `<!-- begin:round39 -->` and `<!-- end:round39 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r39 import ALPHA39, N_TESTS39, OUT39

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT39 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("long_winners_fit.json")
    gross = {g["n"]: g for g in read("gross.json")}
    tested = read("long_winners_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in fit["grid"]:
        g = gross[r["n"]]
        rows.append(
            f"| 103. Long-term winners | N = {r['n']} | "
            f"{pct(r['ann_return'])} | {pct(g['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (November 2010 to 2016, the first month end with three years of share files behind it), "
        "round 8's machine: each month end, buy in equal weights the N of the 200 most traded shares with the best "
        "return over months t−35 to t−12, against a short Nifty position of the same value, beyond the market. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if tested:
        note += "A setting qualified and was tested once on 2017 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 39 ran nothing from 2017; the bar there would have been "
            f"p below 0.05 / {N_TESTS39} = {ALPHA39:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT39 / "report.md").write_text("# Round 39 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round39 -->.*?<!-- end:round39 -->",
        lambda _: f"<!-- begin:round39 -->\n{body}\n<!-- end:round39 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
