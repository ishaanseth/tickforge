"""Table for round 30 (docs/round30_plan.md).

    python scripts/round3/r30report.py

Reads results/round30/illiquidity_fit.json and gross.json; writes results/round30/report.md and refreshes the
table between the `<!-- begin:round30 -->` and `<!-- end:round30 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r30 import ALPHA30, N_TESTS30, OUT30

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT30 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("illiquidity_fit.json")
    gross = {int(g["n"]): g for g in read("gross.json")}
    tested = read("illiquidity_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped |"
        " Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        rows.append(
            f"| 94. Least liquid against most liquid | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[int(r['n'])]['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['skipped']} of {r['months']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose "
        "shares moved most per rupee traded over the last 250 share-file days (Amihud's illiquidity) and sell the "
        "N that moved least, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of "
        "at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so "
        f"round 30 ran nothing from 2021; the bar there would have been p below 0.05 / {N_TESTS30} = {ALPHA30:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT30 / "report.md").write_text("# Round 30 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round30 -->.*?<!-- end:round30 -->",
        lambda _: f"<!-- begin:round30 -->\n{body}\n<!-- end:round30 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
