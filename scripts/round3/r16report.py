"""Table for round 16 (docs/round16_plan.md).

    python scripts/round3/r16report.py

Reads results/round16/fit.json and test.json; writes results/round16/report.md and refreshes the table
between the `<!-- begin:round16 -->` and `<!-- end:round16 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r16 import ALPHA16, N_TESTS16, OUT16

README = ROOT / "README.md"


def read(name: str) -> dict[str, Any]:
    out: dict[str, Any] = json.loads((OUT16 / name).read_text())
    return out


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit, test = read("fit.json"), read("test.json")
    ck = test["checks"]
    dc = ck["double_costs"]
    rows = [
        "| Years | Beyond the market a year | Newey-West t | p (one-sided) | Years up | Before the market adjustment |",
        "|---|---:|---:|---:|---:|---:|",
        f"| 2016 to 2020 (seen before the rule was chosen) | {pct(fit['ann_return'])} | {num(fit['t_nw'])} | "
        f"{fit['p_one_sided']:.2f} | {fit['years_up']} of {fit['years']} | {pct(fit['raw']['ann_return'])} |",
        f"| **2021 to 2026 (the test)** | **{pct(test['ann_return'])}** | {num(test['t_nw'])} | "
        f"{test['p_one_sided']:.2f} | {test['years_up']} of {test['years']} | {pct(ck['raw']['ann_return'])} |",
        f"| 2021 to 2023 | {pct(ck['2021_2023']['ann_return'])} | | {ck['2021_2023']['p_one_sided']:.2f} | "
        f"{ck['2021_2023']['years_up']} of {ck['2021_2023']['years']} | |",
        f"| 2024 on | {pct(ck['2024_on']['ann_return'])} | | {ck['2024_on']['p_one_sided']:.2f} | "
        f"{ck['2024_on']['years_up']} of {ck['2024_on']['years']} | |",
        f"| 2021 to 2026 at twice the costs | {pct(dc['ann_return'])} | | "
        f"{dc['p_one_sided']:.2f} | {dc['years_up']} of {dc['years']} | |",
    ]
    note = (
        "One fixed rule: buy the 10 stock futures with the lowest 60-day beta to the Nifty future and sell the 10 "
        "with the highest, each side scaled to a shrunk beta of one, one return per monthly expiry, net of round 10's "
        f"costs on each side's size. The market beta used for the test ({num(test['beta'])}) was frozen on the fit "
        f"years. Bar: p below 0.05 / {N_TESTS16} = {ALPHA16:.6f}. Passes: {'yes' if test['passes'] else 'no'}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT16 / "report.md").write_text("# Round 16 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round16 -->.*?<!-- end:round16 -->",
        lambda _: f"<!-- begin:round16 -->\n{body}\n<!-- end:round16 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
