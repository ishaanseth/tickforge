"""Table for round 61 (docs/round61_plan.md).

    python scripts/round3/r61report.py

Reads results/round61/fit.json and gross.json; writes results/round61/report.md and refreshes the table between the
`<!-- begin:round61 -->` and `<!-- end:round61 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r61 import ALPHA61, N_TESTS61, OUT61

README = ROOT / "README.md"


def read(name: str) -> Any:
    return json.loads((OUT61 / name).read_text())


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {(g["look"], g["n"]): g for g in read("gross.json")}
    rows = [
        "| Idea | Look-back | Shares a side | Return a year | Before costs | Sharpe before costs | Newey-West t | "
        "Years up | Months skipped | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        g = gross[(r["look"], r["n"])]
        look = "the month" if r["look"] == "month" else "5 days"
        rows.append(
            f"| 125. The month's winners, last day | {look} | {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(g['ann_return_before_costs'])} | {num(g['sharpe'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['skipped']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (monthly stock expiries July 2016 to December 2020, 54 months). On the trading day before "
        "each expiry, the book buys the near-month futures of the shares that rose most over the look-back and sells "
        "those that rose least, closing at the expiry's close, net of round 10's stock futures costs. A setting "
        "qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped "
        "(a month needs 4 times the shares a side). No setting qualified, so round 61 ran nothing from 2021; the bar "
        f"there would have been p below 0.05 / {N_TESTS61} = {ALPHA61:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT61 / "report.md").write_text("# Round 61 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round61 -->.*?<!-- end:round61 -->",
        lambda _: f"<!-- begin:round61 -->\n{body}\n<!-- end:round61 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
