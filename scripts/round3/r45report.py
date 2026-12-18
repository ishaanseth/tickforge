"""Table for round 45 (docs/round45_plan.md).

    python scripts/round3/r45report.py

Reads results/round45/next50_fit.json, gross.json and data_check.json; writes results/round45/report.md and
refreshes the table between the `<!-- begin:round45 -->` and `<!-- end:round45 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r45 import ALPHA45, N_TESTS45, OUT45

README = ROOT / "README.md"
NAMES = {"rebalance": "Sell at the funds' close", "early": "Sell a day earlier"}


def read(name: str) -> Any:
    p = OUT45 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    check = read("data_check.json")
    gross = {g["exit"]: g["ann_return_before_costs"] for g in read("gross.json")}
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in read("next50_fit.json")["grid"]:
        rows.append(
            f"| 109. Buy the Nifty Next 50 additions | {NAMES[r['exit']]} | {pct(r['ann_return'])} | "
            f"{pct(gross[r['exit']])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    fit, test = check["fit"], check["test"]
    note = (
        "Fit years only (2009 to 2016): buy each share announced for the Nifty Next 50 (the CNX Nifty Junior until "
        "2015) at the close after the announcement and sell it at the close before it joins, or a day earlier, "
        "against a short Nifty position. "
        f"The data check placed {fit['placed']} of {fit['additions']} additions in the fit years and "
        f"{test['placed']} of {test['additions']} in the test years, and left out {fit['nifty50_leavers']} and "
        f"{test['nifty50_leavers']} shares that moved down from the Nifty 50. "
        "A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if read("next50_test.json") is not None:
        note += "A setting qualified and was tested once on 2017 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 45 ran nothing from 2017; the bar there would have been "
            f"p below 0.05 / {N_TESTS45} = {ALPHA45:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT45 / "report.md").write_text("# Round 45 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round45 -->.*?<!-- end:round45 -->",
        lambda _: f"<!-- begin:round45 -->\n{body}\n<!-- end:round45 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
