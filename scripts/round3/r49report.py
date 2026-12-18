"""Table for round 49 (docs/round49_plan.md).

    python scripts/round3/r49report.py

Reads results/round49/resid_rev_fit.json, gross.json and data_check.json; writes results/round49/report.md
and refreshes the table between the `<!-- begin:round49 -->` and `<!-- end:round49 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r49 import ALPHA49, N_TESTS49, OUT49

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT49 / name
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
    for r in read("resid_rev_fit.json")["grid"]:
        rows.append(
            f"| 113. Residual reversal in stock futures | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[r['n']])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy "
        "the N stock futures whose share fell most against Nifty over the last 21 trading days, after taking out its "
        "beta and scaling by its own noise over the 231 trading days before, sell the N that rose most, until the "
        "next expiry, beyond the market. "
        f"The data check found a median of {check['median_stocks']:.0f} scored stocks a period, and at least "
        f"{check['min_stocks']}. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if read("resid_rev_test.json") is not None:
        note += "A setting qualified and was tested once on 2021 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 49 ran nothing from 2021; the bar there would have been "
            f"p below 0.05 / {N_TESTS49} = {ALPHA49:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT49 / "report.md").write_text("# Round 49 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round49 -->.*?<!-- end:round49 -->",
        lambda _: f"<!-- begin:round49 -->\n{body}\n<!-- end:round49 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
