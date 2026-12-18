"""Table for round 31 (docs/round31_plan.md).

    python scripts/round3/r31report.py

Reads results/round31/near_high_fit.json and gross.json; writes results/round31/report.md and refreshes the
table between the `<!-- begin:round31 -->` and `<!-- end:round31 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r31 import ALPHA31, N_TESTS31, OUT31

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT31 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("near_high_fit.json")
    gross = {int(g["n"]): g for g in read("gross.json")}
    tested = read("near_high_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped |"
        " Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        rows.append(
            f"| 95. Near the 52-week high | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[int(r['n'])]['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['skipped']} of {r['months']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose "
        "shares closed nearest their highest price of the last 250 share-file days and sell the N furthest below "
        "it, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of "
        "at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so "
        f"round 31 ran nothing from 2021; the bar there would have been p below 0.05 / {N_TESTS31} = {ALPHA31:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT31 / "report.md").write_text("# Round 31 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round31 -->.*?<!-- end:round31 -->",
        lambda _: f"<!-- begin:round31 -->\n{body}\n<!-- end:round31 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
