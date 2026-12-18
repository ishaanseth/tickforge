"""Table for round 56 (docs/round56_plan.md).

    python scripts/round3/r56report.py

Reads results/round56/fit.json and gross.json; writes results/round56/report.md and refreshes the table between the
`<!-- begin:round56 -->` and `<!-- end:round56 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r56 import ALPHA56, N_TESTS56, OUT56

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT56 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {(g["lookback"], g["top"]): g["ann_return_before_costs"] for g in read("gross.json")}
    rows = [
        "| Idea | Lookback | Held | Months | Over cash a year | Before costs | Sharpe | Newey-West t | Years up | "
        "Gold held | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        rows.append(
            f"| 120. Dual momentum among ETFs and gold | {r['lookback']} months | {r['top']} | {r['months']} | "
            f"{pct(r['ann_return'])} | {pct(gross[(r['lookback'], r['top'])])} | {num(r['sharpe'])} | "
            f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {r['held_share']['GOLDBEES']:.0%} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (months to December 2016). At each month end the rule holds the top 1 or 2 of Nifty BeES, "
        "Junior BeES, Bank BeES and Gold BeES by their past return, each only if it beat 6.5% a year over the same "
        "months, from the next day's close; returns are over that cash rate, net of ETF trading costs. Yahoo's "
        "history of these ETFs starts in January 2009, so the first months the code counted (from April or October "
        "2008) held nothing and count as zero. Gold held is the share of days in Gold BeES. A setting qualifies with "
        "a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 56 ran nothing "
        f"from 2017; the bar there would have been p below 0.05 / {N_TESTS56} = {ALPHA56:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT56 / "report.md").write_text("# Round 56 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round56 -->.*?<!-- end:round56 -->",
        lambda _: f"<!-- begin:round56 -->\n{body}\n<!-- end:round56 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
