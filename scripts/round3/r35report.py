"""Table for round 35 (docs/round35_plan.md).

    python scripts/round3/r35report.py

Reads results/round35/index_additions_fit.json, gross.json and data_check.json; writes results/round35/report.md
and refreshes the table between the `<!-- begin:round35 -->` and `<!-- end:round35 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r35 import ALPHA35, N_TESTS35, OUT35

README = ROOT / "README.md"
NAMES = {"rebalance": "Sell at the funds' close", "early": "Sell the day before"}


def read(name: str) -> Any:
    p = OUT35 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("index_additions_fit.json")
    gross = {g["exit"]: g for g in read("gross.json")}
    check = read("data_check.json")
    tested = read("index_additions_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        x = r["exit"]
        rows.append(
            f"| 99. Buy the additions | {NAMES[x]} | {pct(r['ann_return'])} | "
            f"{pct(gross[x]['ann_return_before_costs'])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (2009 to 2016), round 8's share prices and costs: buy each share added to the Nifty 50 at "
        "the close after the announcement and sell it at the close where index funds buy it (or the day before), "
        f"against a short Nifty position of the same value ({check['fit']['placed']} additions in the fit years), "
        "flat between additions, beyond Nifty. A setting qualifies with a Newey-West t of at least 2 and more than "
        "half its years up. No setting qualified, so round 35 ran nothing from 2017; the bar there would have been "
        f"p below 0.05 / {N_TESTS35} = {ALPHA35:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT35 / "report.md").write_text("# Round 35 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round35 -->.*?<!-- end:round35 -->",
        lambda _: f"<!-- begin:round35 -->\n{body}\n<!-- end:round35 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
