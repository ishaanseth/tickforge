"""Table for round 24 (docs/round24_plan.md).

    python scripts/round3/r24report.py

Reads results/round24/fit.json and test.json; writes results/round24/report.md and refreshes the table between
the `<!-- begin:round24 -->` and `<!-- end:round24 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r24 import ALPHA24, N_TESTS24, OUT24

README = ROOT / "README.md"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit: dict[str, Any] = json.loads((OUT24 / "fit.json").read_text())["grid"][0]
    test: dict[str, Any] = json.loads((OUT24 / "test.json").read_text())
    ck = test["checks"]

    def line(label: str, s: dict[str, Any]) -> str:
        return f"| {label} | {pct(s['ann_return'])} | {s['p_one_sided']:.2f} | {s['years_up']} of {s['years']} |"

    rows = [
        "| Years | Beyond the market a year | p (one-sided) | Years up |",
        "|---|---:|---:|---:|",
        line("2009 to 2016 (seen before the rule was chosen)", fit),
        f"| **2017 to 2026 (the test)** | **{pct(test['ann_return'])}** | {test['p_one_sided']:.2f} | "
        f"{test['years_up']} of {test['years']} |",
        line("2017 to 2021", ck["2017_2021"]),
        line("2022 on", ck["2022_on"]),
        line("2017 to 2026 at twice the costs", ck["double_costs"]),
    ]
    note = (
        "One fixed rule: at each month end, buy the 40 of NSE's 200 most traded shares that rose most over the month "
        "just ended, in equal rupees, hedged with Nifty futures, net of round 8's costs. The market beta used for the "
        f"test ({num(test['beta'])}) was frozen on 2009 to 2016. Before the market adjustment the test years returned "
        f"{pct(test['raw_ann_return'])} a year. Bar: p below 0.05 / {N_TESTS24} = {ALPHA24:.6f}. "
        f"Passes: {'yes' if test['passes'] else 'no'}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT24 / "report.md").write_text("# Round 24 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round24 -->.*?<!-- end:round24 -->",
        lambda _: f"<!-- begin:round24 -->\n{body}\n<!-- end:round24 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
