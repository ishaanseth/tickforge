"""Table for round 25 (docs/round25_plan.md).

    python scripts/round3/r25report.py

Reads results/round25/peer_gap_fit.json, gross.json and any peer_gap_test.json; writes results/round25/report.md
and refreshes the table between the `<!-- begin:round25 -->` and `<!-- end:round25 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r25 import ALPHA25, N_TESTS25, OUT25

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT25 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("peer_gap_fit.json")
    gross = {int(g["n"]): g for g in read("gross.json")}
    tested = read("peer_gap_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped |"
        " Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        rows.append(
            f"| 89. Lagged its companions | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[int(r['n'])]['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['skipped']} of {r['months']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose "
        "shares lagged their 20 most similar shares most over the last 20 trading days, sell the N that ran "
        "furthest ahead, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at "
        "least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so no rule "
        f"was run from 2021; the bar there would have been p below 0.05 / {N_TESTS25} = {ALPHA25:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT25 / "report.md").write_text("# Round 25 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round25 -->.*?<!-- end:round25 -->",
        lambda _: f"<!-- begin:round25 -->\n{body}\n<!-- end:round25 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
