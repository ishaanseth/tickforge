"""Table for round 40 (docs/round40_plan.md), whose data check failed.

    python scripts/round3/r40report.py

Reads results/round40/data_check.json; writes results/round40/report.md and refreshes the table between the
`<!-- begin:round40 -->` and `<!-- end:round40 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r40 import ALPHA40, MAX_LEFT_OVER, N_TESTS40, OUT40

README = ROOT / "README.md"


def main() -> None:
    check = json.loads((OUT40 / "data_check.json").read_text())
    rows = [
        "| Years | Events in the universe | Placed | Left-over moves beyond 40% | As a share of placed | Limit |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, label in (("fit", "2009 to 2016"), ("test", "2017 to 2026")):
        w = check[name]
        rows.append(
            f"| {label} | {w['in_universe']} | {w['placed']} | {w['left_over_moves']} | "
            f"{100 * w['left_over_share']:.0f}% | {100 * MAX_LEFT_OVER:.0f}% |"
        )
    note = (
        "The data check failed, so nothing was fitted or tested. Idea 104 still counts, so the bar for later rounds "
        f"is set by {N_TESTS40} tests (p below 0.05 / {N_TESTS40} = {ALPHA40:.6f})."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT40 / "report.md").write_text("# Round 40 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round40 -->.*?<!-- end:round40 -->",
        lambda _: f"<!-- begin:round40 -->\n{body}\n<!-- end:round40 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
