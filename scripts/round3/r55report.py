"""Table for round 55 (docs/round55_plan.md).

    python scripts/round3/r55report.py

Reads results/round55/fit.json and gross.json; writes results/round55/report.md and refreshes the table between the
`<!-- begin:round55 -->` and `<!-- end:round55 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r55 import ALPHA55, N_TESTS55, OUT55

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT55 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {g["n"]: g["ann_return_before_costs"] for g in read("gross.json")}
    fit = read("fit.json")
    rows = [
        "| Idea | N a side | Periods | Return a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
        "|---|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in fit["grid"]:
        rows.append(
            f"| 119. Weights learned from past months | {r['n']} | {r['months']} | {pct(r['ann_return'])} | "
            f"{pct(gross[r['n']])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | {num(r['beta'])} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    w = fit["weights_end_2020"]
    note = (
        "Fit years only (expiries to December 2020, from the first period with 12 earlier periods of slopes), round "
        "10's machine. Each period, each stock's centred ranks on four signals (60-day betting against beta, lottery "
        "stocks, residual momentum and residual reversal) are weighted by the average of every earlier period's "
        "cross-sectional regression slopes; the book is long the N highest and short the N lowest. Returns are net "
        "of round 10's costs with no market adjustment; Beta is to the Nifty future. The learned weights at the end "
        f"of 2020 were {num(100 * w['against_beta'])}, {num(100 * w['lottery'])}, {num(100 * w['resid_mom'])} and "
        f"{num(100 * w['resid_rev'])} percentage points a period from the bottom to the top rank, in that order. A "
        "setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods "
        "skipped. No setting qualified, so round 55 ran nothing from 2021; the bar there would have been p below "
        f"0.05 / {N_TESTS55} = {ALPHA55:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT55 / "report.md").write_text("# Round 55 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round55 -->.*?<!-- end:round55 -->",
        lambda _: f"<!-- begin:round55 -->\n{body}\n<!-- end:round55 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
