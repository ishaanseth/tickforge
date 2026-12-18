"""Table for round 60 (docs/round60_plan.md).

    python scripts/round3/r60report.py

Reads results/round60/fit.json and gross.json; writes results/round60/report.md and refreshes the table between the
`<!-- begin:round60 -->` and `<!-- end:round60 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r60 import ALPHA60, N_TESTS60, OUT60

README = ROOT / "README.md"


def read(name: str) -> Any:
    return json.loads((OUT60 / name).read_text())


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {g["n"]: g for g in read("gross.json")}
    rows = [
        "| Idea | Shares a side | Return a year | Before costs | Sharpe before costs | Sharpe | Newey-West t | "
        "Years up | Months up | Qualifies? |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        g = gross[r["n"]]
        rows.append(
            f"| 124. Away from max pain, fewer shares | {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(g['ann_return_before_costs'])} | {num(g['sharpe'])} | {num(r['sharpe'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['months_up']:.0%} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (monthly stock expiries July 2016 to December 2020), which round 59 had already used. On the "
        "trading day before each expiry, the book buys the near-month futures of the shares whose max pain is "
        "furthest below the future's close and sells those whose max pain is furthest above it, closing at the "
        "expiry's close, net of round 10's stock futures costs. No setting qualified, so round 60 ran nothing from "
        f"2021; the bar there would have been p below 0.05 / {N_TESTS60} = {ALPHA60:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT60 / "report.md").write_text("# Round 60 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round60 -->.*?<!-- end:round60 -->",
        lambda _: f"<!-- begin:round60 -->\n{body}\n<!-- end:round60 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
