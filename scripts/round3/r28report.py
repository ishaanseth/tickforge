"""Table for round 28 (docs/round28_plan.md).

    python scripts/round3/r28report.py

Reads results/round28/overnight_fit.json and gross.json; writes results/round28/report.md and refreshes the
table between the `<!-- begin:round28 -->` and `<!-- end:round28 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r28 import ALPHA28, N_TESTS28, OUT28

README = ROOT / "README.md"
SIDES = {"high": "Buy overnight risers", "low": "Buy overnight fallers"}


def read(name: str) -> Any:
    p = OUT28 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("overnight_fit.json")
    gross = {(g["side"], int(g["n"])): g for g in read("gross.json")}
    tested = read("overnight_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped |"
        " Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        rows.append(
            f"| 92. Overnight moves | {SIDES[r['side']]}, N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[(r['side'], int(r['n']))]['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['skipped']} of {r['months']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's book: each share's overnight moves (open "
        "over the previous close) summed over the last 20 share-file days; buy the N stock futures with the highest "
        "sums and sell the N lowest, or the reverse, in equal rupees, net of round 10's costs. A setting qualifies "
        "with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No "
        f"setting qualified, so no rule was run from 2021; the bar there would have been p below 0.05 / {N_TESTS28} "
        f"= {ALPHA28:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT28 / "report.md").write_text("# Round 28 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round28 -->.*?<!-- end:round28 -->",
        lambda _: f"<!-- begin:round28 -->\n{body}\n<!-- end:round28 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
