"""Table for round 34 (docs/round34_plan.md).

    python scripts/round3/r34report.py

Reads results/round34/before_rbi_fit.json and gross.json; writes results/round34/report.md and refreshes the
table between the `<!-- begin:round34 -->` and `<!-- end:round34 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r34 import ALPHA34, N_TESTS34, OUT34

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT34 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("before_rbi_fit.json")
    gross = {int(g["hold"]): g for g in read("gross.json")}
    tested = read("before_rbi_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond Bank Nifty a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        h = int(r["hold"])
        rows.append(
            f"| 98. Before the RBI | {h} day{'s' if h > 1 else ''} | {pct(r['ann_return'])} | "
            f"{pct(gross[h]['ann_return_before_costs'])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (17 Sep 2007 to 2016), round 5's machine on Bank Nifty: long the Bank Nifty future over the "
        "last 1 or 2 Indian trading days before each RBI policy announcement (59 in the fit years), flat otherwise, "
        "net of round 5's costs and carry, beyond Bank Nifty itself. A setting qualifies with a Newey-West t of at "
        "least 2 and more than half its years up. No setting qualified, so round 34 ran nothing from 2017; the bar "
        f"there would have been p below 0.05 / {N_TESTS34} = {ALPHA34:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT34 / "report.md").write_text("# Round 34 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round34 -->.*?<!-- end:round34 -->",
        lambda _: f"<!-- begin:round34 -->\n{body}\n<!-- end:round34 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
