"""Table for round 33 (docs/round33_plan.md).

    python scripts/round3/r33report.py

Reads results/round33/before_fed_fit.json and gross.json; writes results/round33/report.md and refreshes the
table between the `<!-- begin:round33 -->` and `<!-- end:round33 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r33 import ALPHA33, N_TESTS33, OUT33

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT33 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("before_fed_fit.json")
    gross = {int(g["hold"]): g for g in read("gross.json")}
    tested = read("before_fed_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Sensex 1997-2007 |"
        " Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        h = int(r["hold"])
        rows.append(
            f"| 97. Before the Fed | {h} day{'s' if h > 1 else ''} | {pct(r['ann_return'])} | "
            f"{pct(gross[h]['ann_return_before_costs'])} | {num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
            f"{pct(r['pre_sample']['ann_return'])} | {'yes' if r['qualifies'] else 'no'} | "
            f"{'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (17 Sep 2007 to 2016), round 5's machine: long the Nifty future over the last 1 or 2 Indian "
        "trading days up to each scheduled Fed announcement (75 in the fit years), flat otherwise, net of round 5's "
        "costs and carry, beyond the market. A setting qualifies with a Newey-West t of at least 2, more than half "
        "its years up and a positive mean on the Sensex from 1997 to 2007. No setting qualified, so round 33 ran "
        f"nothing from 2017; the bar there would have been p below 0.05 / {N_TESTS33} = {ALPHA33:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT33 / "report.md").write_text("# Round 33 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round33 -->.*?<!-- end:round33 -->",
        lambda _: f"<!-- begin:round33 -->\n{body}\n<!-- end:round33 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
