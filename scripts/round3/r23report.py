"""Table for round 23 (docs/round23_plan.md).

    python scripts/round3/r23report.py

Reads results/round23/*_fit.json and any *_test.json; writes results/round23/report.md and refreshes the
table between the `<!-- begin:round23 -->` and `<!-- end:round23 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r23 import ALPHA23, IDEAS23, LABELS23, N_TESTS23, OUT23

README = ROOT / "README.md"


def read(name: str) -> dict[str, Any] | None:
    p = OUT23 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def setting(r: dict[str, Any]) -> str:
    return f"12 to 1 months, top half, N = {r['n']}"


def main() -> None:
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|:---:|:---:|",
    ]
    for key in IDEAS23:
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        tested = read(f"{key}_test.json") is not None
        for r in fit["grid"]:
            rows.append(
                f"| {LABELS23[key]} | {setting(r)} | {pct(r['ann_return'])} | {pct(r['before_costs'])} | "
                f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} | "
                f"{'yes' if tested else 'no'} |"
            )
    note = (
        "Fit years only (2009 to 2016), round 8's book: the N chosen"
        " shares among the 200 most traded, bought in equal weights against a short in Nifty, net of round "
        "8's costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No "
        f"setting qualified, so no rule was run from 2017; the bar there would have been p below 0.05 / {N_TESTS23} "
        f"= {ALPHA23:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT23 / "report.md").write_text("# Round 23 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round23 -->.*?<!-- end:round23 -->",
        lambda _: f"<!-- begin:round23 -->\n{body}\n<!-- end:round23 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
