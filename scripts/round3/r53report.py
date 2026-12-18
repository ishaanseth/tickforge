"""Table for round 53 (docs/round53_plan.md).

    python scripts/round3/r53report.py

Reads results/round53/fit.json, gross.json and data_check.json; writes results/round53/report.md and refreshes the
table between the `<!-- begin:round53 -->` and `<!-- end:round53 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r53 import ALPHA53, N_TESTS53, OUT53

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT53 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {g["lookback"]: g["ann_return_before_costs"] for g in read("gross.json")}
    rows = [
        "| Idea | Lookback | Periods | Return a year | Before costs | Newey-West t | Years up | Held | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        rows.append(
            f"| 117. Rotating among the futures signals | {r['lookback']} periods | {r['months']} | "
            f"{pct(r['ann_return'])} | {pct(gross[r['lookback']])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['held_share']:.0%} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries to December 2020; the rotation starts once every signal has its lookback behind "
        "it), round 10's machine with 20 futures a side for each of five signals: betting against beta, lottery "
        "stocks, residual momentum, residual reversal and plain momentum. Each period the rotation holds the average "
        "of the signals whose net returns over the lookback summed above zero; Held is the share of signal-periods "
        "held. Returns are net of round 10's costs with no market adjustment. A setting qualifies with a Newey-West "
        "t of at least 2 and more than half its years up. No setting qualified, so round 53 ran nothing from 2021; "
        f"the bar there would have been p below 0.05 / {N_TESTS53} = {ALPHA53:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT53 / "report.md").write_text("# Round 53 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round53 -->.*?<!-- end:round53 -->",
        lambda _: f"<!-- begin:round53 -->\n{body}\n<!-- end:round53 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
