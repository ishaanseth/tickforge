"""Table for round 27 (docs/round27_plan.md).

    python scripts/round3/r27report.py

Reads results/round26/delivery_rise_fit.json and results/round27/test.json; writes results/round27/report.md and
refreshes the table between the `<!-- begin:round27 -->` and `<!-- end:round27 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r26 import OUT26
from r27 import ALPHA27, N_TESTS27, OUT27, RULE27

README = ROOT / "README.md"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    grid = json.loads((OUT26 / "delivery_rise_fit.json").read_text())["grid"]
    fit: dict[str, Any] = next(r for r in grid if r["n"] == RULE27["n"])
    test: dict[str, Any] = json.loads((OUT27 / "test.json").read_text())
    ck = test["checks"]

    def line(label: str, s: dict[str, Any]) -> str:
        return f"| {label} | {pct(s['ann_return'])} | {s['p_one_sided']:.2f} | {s['years_up']} of {s['years']} |"

    rows = [
        "| Expiries | Beyond the market a year | p (one-sided) | Years up |",
        "|---|---:|---:|---:|",
        line("July 2016 to 2020 (seen before the rule was chosen)", fit),
        f"| **2021 to 2026 (the test)** | **{pct(test['ann_return'])}** | {test['p_one_sided']:.2f} | "
        f"{test['years_up']} of {test['years']} |",
        line("2021 to 2023", ck["2021_2023"]),
        line("2024 on", ck["2024_on"]),
        line("2021 to 2026 at twice the costs", ck["double_costs"]),
        line("Bought side less the market", ck["long_side_vs_market"]),
        line("Sold side: the market less the shares sold", ck["short_side_vs_market"]),
    ]
    note = (
        "One fixed rule: at each stock-futures expiry, buy the 20 stock futures whose shares' delivery share rose most "
        "over the last 20 trading days against the last 250, sell the 20 where it fell most, in equal rupees, net of "
        f"round 10's costs. The market beta used for the test ({num(test['beta'])}) was frozen on round 26's fit "
        f"years. Before the market adjustment the test years returned {pct(ck['raw']['ann_return'])} a year. Bar: p "
        f"below 0.05 / {N_TESTS27} = {ALPHA27:.6f}. Passes: {'yes' if test['passes'] else 'no'}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT27 / "report.md").write_text("# Round 27 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round27 -->.*?<!-- end:round27 -->",
        lambda _: f"<!-- begin:round27 -->\n{body}\n<!-- end:round27 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
