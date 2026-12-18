"""Table for round 46 (docs/round46_plan.md).

    python scripts/round3/r46report.py

Reads results/round46/resid_mom_fit.json, gross.json and data_check.json; writes results/round46/report.md
and refreshes the table between the `<!-- begin:round46 -->` and `<!-- end:round46 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r46 import ALPHA46, N_TESTS46, OUT46

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT46 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("resid_mom_fit.json")
    gross = {g["n"]: g for g in read("gross.json")}
    tested = read("resid_mom_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in fit["grid"]:
        g = gross[r["n"]]
        rows.append(
            f"| 110. Residual momentum | N = {r['n']} | "
            f"{pct(r['ann_return'])} | {pct(g['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (2009 to 2016), round 8's machine: each month end, buy in equal weights the N of the 200 "
        "most traded shares whose daily return over months t−11 to t−1, regressed on Nifty's, had the highest "
        "intercept per unit of residual noise, against a short Nifty position of the same value, beyond the market. "
        "Round 8's plain momentum on the same shares and years made between −6.1% and −1.3% a year. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if tested:
        note += "A setting qualified and was tested once on 2017 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 46 ran nothing from 2017; the bar there would have been "
            f"p below 0.05 / {N_TESTS46} = {ALPHA46:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT46 / "report.md").write_text("# Round 46 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round46 -->.*?<!-- end:round46 -->",
        lambda _: f"<!-- begin:round46 -->\n{body}\n<!-- end:round46 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
