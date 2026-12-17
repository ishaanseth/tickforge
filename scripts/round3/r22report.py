"""Table for round 22 (docs/round22_plan.md).

    python scripts/round3/r22report.py

Reads results/round21/moon_fit.json and results/round22/test.json; writes results/round22/report.md and refreshes
the table between the `<!-- begin:round22 -->` and `<!-- end:round22 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r21 import OUT21
from r22 import ALPHA22, N_TESTS22, OUT22, RULE22

README = ROOT / "README.md"


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit: dict[str, Any] = json.loads((OUT21 / "moon_fit.json").read_text())
    test: dict[str, Any] = json.loads((OUT22 / "test.json").read_text())
    row = next(r for r in fit["grid"] if all(r[k] == v for k, v in RULE22.items()))
    ck = test["checks"]

    def line(label: str, s: dict[str, Any]) -> str:
        return f"| {label} | {pct(s['ann_return'])} | {s['p_one_sided']:.2f} | {s['years_up']} of {s['years']} |"

    rows = [
        "| Years | Beyond the market a year | p (one-sided) | Years up |",
        "|---|---:|---:|---:|",
        f"| Sensex, 1997 to 2007 (seen in round 21) | {pct(row['pre_sample']['ann_return'])} | | |",
        line("2007 to 2016 (seen in round 21)", row),
        f"| **2017 to 2026 (the test)** | **{pct(test['ann_return'])}** | {test['p_one_sided']:.2f} | "
        f"{test['years_up']} of {test['years']} |",
        line("2017 to 2021", ck["2017_2021"]),
        line("2022 on", ck["2022_on"]),
        line("2017 to 2026 at twice the costs", ck["double_costs"]),
    ]
    note = (
        "One fixed rule: long Nifty futures on days within 7 days of a new moon, short within 7 days of a full moon, "
        "close to close, net of round 5's costs and a carry of 5% a year. The market beta used for the test "
        f"({num(test['beta'])}) was round 21's estimate on 2007 to 2016. Bar: p below 0.05 / {N_TESTS22} = "
        f"{ALPHA22:.6f}. Passes: {'yes' if test['passes'] else 'no'}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT22 / "report.md").write_text("# Round 22 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round22 -->.*?<!-- end:round22 -->",
        lambda _: f"<!-- begin:round22 -->\n{body}\n<!-- end:round22 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
