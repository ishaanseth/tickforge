"""Table for round 21 (docs/round21_plan.md).

    python scripts/round3/r21report.py

Reads results/round21/moon_fit.json and any moon_test.json; writes results/round21/report.md and refreshes the
table between the `<!-- begin:round21 -->` and `<!-- end:round21 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r21 import ALPHA21, N_TESTS21, OUT21

README = ROOT / "README.md"
LABEL = "85. The moon"
MODES = {"long_flat": "long near new moons", "long_short": "long near new moons, short near full moons"}


def read(name: str) -> dict[str, Any] | None:
    p = OUT21 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("moon_fit.json")
    assert fit is not None
    tested = read("moon_test.json") is not None
    rows = [
        "| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Sensex 1997 to 2007 | Qualifies? "
        "| Tested? |",
        "|---|---|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        rows.append(
            f"| {LABEL} | within {r['k']} days, {MODES[r['mode']]} | {pct(r['ann_return'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {pct(r['pre_sample']['ann_return'])} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
        )
    note = (
        "Fit years only (17 Sep 2007 to 2016), round 5's Nifty futures book, close to close, net of round 5's costs "
        "and carry. The Sensex column is the pre-sample check, 1 Jul 1997 to 14 Sep 2007 on the Sensex alone. A "
        "setting qualifies with a Newey-West t of at least 2, more than half its fit years up and a positive "
        "pre-sample return. No setting qualified, so no rule was run on 2017 onwards; the bar there would have been "
        f"p below 0.05 / {N_TESTS21} = {ALPHA21:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT21 / "report.md").write_text("# Round 21 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round21 -->.*?<!-- end:round21 -->",
        lambda _: f"<!-- begin:round21 -->\n{body}\n<!-- end:round21 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
