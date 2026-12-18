"""Table for round 43 (docs/round43_plan.md).

    python scripts/round3/r43report.py

Reads results/round43/low_speculation_fit.json, gross.json and data_check.json; writes results/round43/report.md
and refreshes the table between the `<!-- begin:round43 -->` and `<!-- end:round43 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r43 import ALPHA43, N_TESTS43, OUT43

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT43 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    check = read("data_check.json")
    gross = {g["n"]: g["ann_return_before_costs"] for g in read("gross.json")}
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in read("low_speculation_fit.json")["grid"]:
        rows.append(
            f"| 107. Little futures trading against the share's | N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[r['n']])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy "
        "the N stock futures with the least rupees traded in the futures over the last 20 days against the rupees "
        "traded in the share, sell the N with the most, until the next expiry, beyond the market. "
        f"The data check scored {100 * check['scored_share']:.1f}% of the futures. A setting qualifies with a "
        "Newey-West t of at least 2 and more than half its years up. "
    )
    if read("low_speculation_test.json") is not None:
        note += "A setting qualified and was tested once on 2021 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so round 43 ran nothing from 2021; the bar there would have been "
            f"p below 0.05 / {N_TESTS43} = {ALPHA43:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT43 / "report.md").write_text("# Round 43 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round43 -->.*?<!-- end:round43 -->",
        lambda _: f"<!-- begin:round43 -->\n{body}\n<!-- end:round43 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
