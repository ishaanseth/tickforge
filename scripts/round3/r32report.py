"""Table for round 32 (docs/round32_plan.md).

    python scripts/round3/r32report.py

Reads results/round32/data_check.json; writes results/round32/report.md and refreshes the table between the
`<!-- begin:round32 -->` and `<!-- end:round32 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r32 import ALPHA32, CHECK_MIN, N_TESTS32, OUT32

README = ROOT / "README.md"


def main() -> None:
    chk = json.loads((OUT32 / "data_check.json").read_text())
    rows = [
        "| Year | Stocks with a slope and a straddle, median a period | Fewest in a period |",
        "|---|---:|---:|",
    ]
    for y, v in chk["ranked_with_straddle_by_year"].items():
        rows.append(f"| {y} | {v['median']:.0f} | {v['min']} |")
    note = (
        "Of round 12's 100 stocks with the most option open interest, those whose options of both the period "
        "expiry and the next one traded at one strike (call and put) on the signal day, and which had a straddle "
        f"at entry. The plan needed at least {CHECK_MIN} in 90% of fit periods (July 2016 to December 2020 "
        f"expiries); {100 * chk['periods_below_40']:.0f}% of fit periods fell short, so the check failed and "
        f"nothing was fitted or tested. Idea 96 still counts: the bar is now p below 0.05 / {N_TESTS32} = "
        f"{ALPHA32:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT32 / "report.md").write_text("# Round 32 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round32 -->.*?<!-- end:round32 -->",
        lambda _: f"<!-- begin:round32 -->\n{body}\n<!-- end:round32 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
