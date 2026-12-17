"""Table for round 16 (docs/round20_plan.md).

    python scripts/round3/r16report.py

Reads results/round20/fit.json and test.json; writes results/round20/report.md and refreshes the table
between the `<!-- begin:round20 -->` and `<!-- end:round20 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r20 import ALPHA20, N_TESTS20, OUT20

README = ROOT / "README.md"


def read(name: str) -> dict[str, Any]:
    out: dict[str, Any] = json.loads((OUT20 / name).read_text())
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
        "One fixed rule: at each monthly expiry, sell equal amounts of the 20 stock futures whose shares' rupee "
        "trading over the last 20 days fell furthest against the 120 days before, and buy Nifty futures for the same "
        "total, net of round 10's stock futures costs and round 5's Nifty futures costs. The market beta used for the "
        f"test ({num(test['beta'])}) was frozen on the fit years, which were seen in rounds 18 and 19 before the rule "
        f"was chosen. Bar: p below 0.05 / {N_TESTS20} = {ALPHA20:.6f}. Passes: {'yes' if test['passes'] else 'no'}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT20 / "report.md").write_text("# Round 20 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round20 -->.*?<!-- end:round20 -->",
        lambda _: f"<!-- begin:round20 -->\n{body}\n<!-- end:round20 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
