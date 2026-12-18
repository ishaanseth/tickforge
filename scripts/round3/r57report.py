"""Table for round 57 (docs/round57_plan.md).

    python scripts/round3/r57report.py

Reads results/round57/fit.json and gross.json; writes results/round57/report.md and refreshes the table between the
`<!-- begin:round57 -->` and `<!-- end:round57 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r57 import ALPHA57, N_TESTS57, OUT57

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT57 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {(g["days_before"], g["threshold"]): g["ann_return_before_costs"] for g in read("gross.json")}
    rows = [
        "| Idea | Days before | Threshold | Trades | Won | Return a year | Before costs | Newey-West t | Years up | "
        "Qualifies? |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        key = (r["days_before"], r["threshold"])
        rows.append(
            f"| 121. Toward max pain | {r['days_before']} | {pct(r['threshold'])} | {r['trades']} | "
            f"{r['won_share']:.0%} | {pct(r['ann_return'])} | {pct(gross[key])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries June 2016 to December 2020), every Nifty and Bank Nifty option expiry. D trading "
        "days before each expiry, the rule finds the strike where option buyers' total payout would be smallest "
        "(max pain) from that day's open interest, and buys the near-month index future if max pain is above the "
        "index by more than the threshold, or sells it if below, until the expiry's close. Each index has half the "
        "capital; returns are net of index futures costs with no market adjustment. Won is the share of trades that "
        "made money after costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years "
        f"up. No setting qualified, so round 57 ran nothing from 2021; the bar there would have been p below 0.05 / "
        f"{N_TESTS57} = {ALPHA57:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT57 / "report.md").write_text("# Round 57 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round57 -->.*?<!-- end:round57 -->",
        lambda _: f"<!-- begin:round57 -->\n{body}\n<!-- end:round57 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
