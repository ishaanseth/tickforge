"""Table for round 26 (docs/round26_plan.md).

    python scripts/round3/r26report.py

Reads results/round26/delivery_rise_fit.json and gross.json; writes results/round26/report.md and refreshes the
table between the `<!-- begin:round26 -->` and `<!-- end:round26 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r26 import ALPHA26, N_TESTS26, OUT26

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT26 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("delivery_rise_fit.json")
    gross = {int(g["n"]): g for g in read("gross.json")}
    tested = read("delivery_rise_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped |"
        " Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        rows.append(
            f"| 90. Delivery share rose | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[int(r['n'])]['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['skipped']} of {r['months']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose "
        "shares' delivery share over the last 20 trading days rose most above its mean over the last 250, sell the "
        "N where it fell most, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of "
        "at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so "
        f"round 26 ran nothing from 2021; the bar there would have been p below 0.05 / {N_TESTS26} = {ALPHA26:.6f}. "
        "Round 27 then tested N = 20 once."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT26 / "report.md").write_text("# Round 26 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round26 -->.*?<!-- end:round26 -->",
        lambda _: f"<!-- begin:round26 -->\n{body}\n<!-- end:round26 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
