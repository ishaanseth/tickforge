"""Table for round 47 (docs/round47_plan.md).

    python scripts/round3/r47report.py

Reads results/round47/resid_mom_fit.json, gross.json and data_check.json; writes results/round47/report.md
and refreshes the table between the `<!-- begin:round47 -->` and `<!-- end:round47 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r47 import ALPHA47, N_TESTS47, OUT47

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT47 / name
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
    for r in read("resid_mom_fit.json")["grid"]:
        rows.append(
            f"| 111. Residual momentum in stock futures | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[r['n']])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy "
        "the N stock futures whose share had the highest daily return beyond Nifty per unit of its own noise over "
        "the 231 trading days ending a month before, sell the N with the lowest, until the next expiry, beyond the "
        "market. "
        f"The data check found a median of {check['median_stocks']:.0f} scored stocks a period, and at least "
        f"{check['min_stocks']}. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if read("resid_mom_test.json") is not None:
        note += "A setting qualified and was tested once on 2021 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 47 ran nothing from 2021; the bar there would have been "
            f"p below 0.05 / {N_TESTS47} = {ALPHA47:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT47 / "report.md").write_text("# Round 47 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round47 -->.*?<!-- end:round47 -->",
        lambda _: f"<!-- begin:round47 -->\n{body}\n<!-- end:round47 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
