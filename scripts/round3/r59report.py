"""Table for round 59 (docs/round59_plan.md).

    python scripts/round3/r59report.py

Reads results/round59/fit.json and gross.json; writes results/round59/report.md and refreshes the table between the
`<!-- begin:round59 -->` and `<!-- end:round59 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r59 import ALPHA59, N59, N_TESTS59, OUT59

README = ROOT / "README.md"


def read(name: str) -> Any:
    return json.loads((OUT59 / name).read_text())


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {(g["days_before"], g["direction"]): g for g in read("gross.json")}
    rows = [
        "| Idea | Days before | Direction | Return a year | Before costs | t before costs | Sharpe | Newey-West t | "
        "Years up | Months up | Qualifies? |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        g = gross[(r["days_before"], r["direction"])]
        rows.append(
            f"| 123. Stocks and max pain | {r['days_before']} | {r['direction']} | {pct(r['ann_return'])} | "
            f"{pct(g['ann_return_before_costs'])} | {num(g['t_nw'])} | {num(r['sharpe'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['months_up']:.0%} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        f"Fit years only (monthly stock expiries July 2016 to December 2020, 54 months). D trading days before each "
        f"expiry, each share's max pain comes from its option open interest; the book buys the near-month futures of "
        f"the {N59} shares whose max pain is furthest in the chosen direction from the future's close and sells the "
        f"{N59} at the other end, closing at the expiry's close. Returns are long less short, net of round 10's stock "
        f"futures costs on both sides, with no market adjustment. A setting qualifies with a Newey-West t of at least "
        f"2, more than half its years up and at most 10% of months skipped. No setting qualified, so round 59 ran "
        f"nothing from 2021; the bar there would have been p below 0.05 / {N_TESTS59} = {ALPHA59:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT59 / "report.md").write_text("# Round 59 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round59 -->.*?<!-- end:round59 -->",
        lambda _: f"<!-- begin:round59 -->\n{body}\n<!-- end:round59 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
