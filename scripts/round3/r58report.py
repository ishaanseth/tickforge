"""Table for round 58 (docs/round58_plan.md).

    python scripts/round3/r58report.py

Reads results/round58/test.json and fit_years.json; writes results/round58/report.md and refreshes the table between
the `<!-- begin:round58 -->` and `<!-- end:round58 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r58 import OUT58

README = ROOT / "README.md"


def read(name: str) -> Any:
    return json.loads((OUT58 / name).read_text())


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def row(name: str, s: dict[str, Any]) -> str:
    return (
        f"| {name} | {pct(s['ann_return'])} | {num(s['sharpe'])} | {s['p_one_sided']:.3f} | "
        f"{s['years_up']} of {s['years']} |"
    )


def main() -> None:
    t = read("test.json")
    c = t["checks"]
    f = read("fit_years.json")
    rows = [
        "| 122. Away from max pain, 2021 to Nov 2026 | Return a year | Sharpe | One-sided p | Years up |",
        "|---|---:|---:|---:|---:|",
        row("**The test, after costs**", t),
        row("Before costs", c["before_costs"]),
        row("Twice the costs", c["double_costs"]),
        row("2021 to 2023", c["2021_2023"]),
        row("2024 on", c["2024_on"]),
        row("Nifty alone", c["NIFTY"]),
        row("Bank Nifty alone", c["BANKNIFTY"]),
        row("Fit years 2016 to 2020, after costs (seen before the rule was chosen)", f["after_costs"]),
    ]
    note = (
        f"{t['trades']} trades on the test years, {t['won_share']:.0%} of them making money after costs. "
        f"The rule passes only with p below 0.05 / 122 = {t['bar']:.6f}, a positive mean and more than half its years "
        f"up; it {'passed' if t['passes'] else 'did not pass'}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT58 / "report.md").write_text("# Round 58 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round58 -->.*?<!-- end:round58 -->",
        lambda _: f"<!-- begin:round58 -->\n{body}\n<!-- end:round58 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
