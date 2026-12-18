"""Table for round 44 (docs/round44_plan.md).

    python scripts/round3/r44report.py

Reads results/round44/cheap_at_entry_fit.json, gross.json and data_check.json; writes results/round44/report.md
and refreshes the table between the `<!-- begin:round44 -->` and `<!-- end:round44 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r44 import ALPHA44, N_TESTS44, OUT44

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT44 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    check = read("data_check.json")
    gross_rows = read("gross.json")
    gross = {g["n"]: g["ann_return_before_costs"] for g in gross_rows}
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in read("cheap_at_entry_fit.json")["grid"]:
        rows.append(
            f"| 107. Little futures trading against the share's | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[r['n']])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's machine: on the day after each monthly "
        "expiry, buy at the close the N stock futures cheapest against their share's close that day and sell the N "
        "dearest, until the next expiry, beyond the market. "
        f"The data check found the share's close for {100 * check['found_share']:.0f}% of the futures and dropped "
        f"{100 * check['dropped_share']:.1f}% of the gaps as beyond ±5%. "
        + " ".join(
            f"At N = {g['n']} the cheap futures stood {100 * g['split']['gap_at_entry']:.1f}% further below their "
            f"shares than the dear ones; they beat them by {100 * g['split']['futures_cheap_minus_dear_month']:.2f}% "
            f"a month before costs, while their shares did "
            f"{100 * -g['split']['shares_cheap_minus_dear_month']:.2f}% a month worse."
            for g in gross_rows
        )
        + " A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if read("cheap_at_entry_test.json") is not None:
        note += "A setting qualified and was tested once on 2021 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 44 ran nothing from 2021; the bar there would have been "
            f"p below 0.05 / {N_TESTS44} = {ALPHA44:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT44 / "report.md").write_text("# Round 44 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round44 -->.*?<!-- end:round44 -->",
        lambda _: f"<!-- begin:round44 -->\n{body}\n<!-- end:round44 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
