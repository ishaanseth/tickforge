"""Table for round 52 (docs/round52_plan.md).

    python scripts/round3/r52report.py

Reads results/round52/momentum_fit.json, gross.json and data_check.json; writes results/round52/report.md
and refreshes the table between the `<!-- begin:round52 -->` and `<!-- end:round52 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r52 import ALPHA52, N_TESTS52, OUT52

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT52 / name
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
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Skipped | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("momentum_fit.json")["grid"]:
        rows.append(
            f"| 116. Momentum in stock futures | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[r['n']])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{r['skipped']} of {r['months']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy "
        "the N stock futures whose share rose most over the 231 trading days ending a month before, sell the N that "
        "rose least, until the next expiry, beyond the market. Round 10's share returns start in May 2016, so the "
        f"first year of periods had too little history: the data check found {check['share_below_80']:.0%} of "
        "periods with under 80 scored stocks, which dropped N = 20 as the plan said, and N = 10 skipped "
        "those periods. A setting qualifies with a Newey-West t of at least 2, more than half its years up and "
        "at most 10% of its periods skipped. "
    )
    if read("momentum_test.json") is not None:
        note += "A setting qualified and was tested once on 2021 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 52 ran nothing from 2021; the bar there would have been "
            f"p below 0.05 / {N_TESTS52} = {ALPHA52:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT52 / "report.md").write_text("# Round 52 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round52 -->.*?<!-- end:round52 -->",
        lambda _: f"<!-- begin:round52 -->\n{body}\n<!-- end:round52 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
