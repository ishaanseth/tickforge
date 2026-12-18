"""Table for round 51 (docs/round51_plan.md).

    python scripts/round3/r51report.py

Reads results/round51/fit.json, gross.json and data_check.json; writes results/round51/report.md
and refreshes the table between the `<!-- begin:round51 -->` and `<!-- end:round51 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r51 import ALPHA51, N_TESTS51, OUT51

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT51 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    check = read("data_check.json")
    gross = {g["point"]: g["ann_return_before_costs"] for g in read("gross.json")}
    names = {"NIFTY": "Nifty weekly", "BANKNIFTY": "Bank Nifty weekly", "both": "both"}
    rows = [
        "| Idea | Options | Weeks | Return a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        rows.append(
            f"| 115. Selling options on their last day | {names[r['point']]} | {r['weeks']} | "
            f"{pct(r['ann_return'])} | {pct(gross[r['point']])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (weekly expiries to December 2020: Bank Nifty from June 2016, Nifty from February 2019): "
        "at the close of the trading day before each weekly expiry, sell the expiring at-the-money call and put "
        "and hold them to expiry with no hedge, per rupee of index notional, summed over each month's weeks, net "
        f"of round 9's option costs, with no market adjustment. The data check priced all {check['both']['weeks']} "
        "fit weeks. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if read("test.json") is not None:
        note += "A setting qualified and was tested once on 2021 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 51 ran nothing from 2021; the bar there would have been "
            f"p below 0.05 / {N_TESTS51} = {ALPHA51:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT51 / "report.md").write_text("# Round 51 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round51 -->.*?<!-- end:round51 -->",
        lambda _: f"<!-- begin:round51 -->\n{body}\n<!-- end:round51 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
