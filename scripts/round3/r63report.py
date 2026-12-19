"""Table for round 63 (docs/round63_plan.md).

    python scripts/round3/r63report.py

Reads results/round63/fit.json and gross.json; writes results/round63/report.md and refreshes the table between the
`<!-- begin:round63 -->` and `<!-- end:round63 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r63 import ALPHA63, N_TESTS63, OUT63

README = ROOT / "README.md"
LABEL = {"both": "Call change less put change", "call": "Call change", "put": "Put change, reversed"}


def read(name: str) -> Any:
    return json.loads((OUT63 / name).read_text())


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {(g["score"], g["n"]): g for g in read("gross.json")}
    rows = [
        "| Idea | Score | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | "
        "Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        g = gross[(r["score"], r["n"])]
        rows.append(
            f"| 127. Implied volatility changes | {LABEL[r['score']]} | {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(g['ann_return'])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (monthly stock expiries July 2016 to December 2020, 54 months), beyond the market as round 10 "
        "measures it. Signals are read at each expiry day's close and traded at the next day's close (docs/METHOD.md "
        "rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% "
        "of months skipped. None qualified, so round 63 ran nothing from 2021; the bar there would have been p below "
        f"0.05 / {N_TESTS63} = {ALPHA63:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT63 / "report.md").write_text("# Round 63 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(r"<!-- begin:round63 -->.*?<!-- end:round63 -->",
                 lambda _: f"<!-- begin:round63 -->\n{body}\n<!-- end:round63 -->", text, flags=re.DOTALL)  # fmt: skip
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
