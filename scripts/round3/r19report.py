"""Tables for round 15 (docs/round19_plan.md).

    python scripts/round3/r19report.py

Reads results/round19/*_fit.json and any *_test.json; writes results/round19/report.md and refreshes the
table between the `<!-- begin:round19 -->` and `<!-- end:round19 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r19 import ALPHA19, N_TESTS19, OUT19

README = ROOT / "README.md"
LABEL = "83. Volume ratio, long the highest, short the lowest"


def read(name: str) -> dict[str, Any] | None:
    p = OUT19 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def setting(r: dict[str, Any]) -> str:
    return f"20 days against 120, N = {r['n']}"


def main() -> None:
    rows = [
        "| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|:---:|:---:|",
    ]
    for key in ("volume_ratio",):
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        tested = read(f"{key}_test.json") is not None
        for r in fit["grid"]:
            rows.append(
                f"| {LABEL} | {setting(r)} | {pct(r['ann_return'])} | {num(r['t_nw'])} | "
                f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
            )
    note = (
        "Fit periods only (expiries July 2016 to December 2020), round 10's long-short book of stock futures, one "
        "return per monthly expiry, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, "
        "more than half its years up and at most 10% of its periods skipped. No setting qualified, so no rule was "
        f"run on 2021 to 2026; the bar there would have been p below 0.05 / {N_TESTS19} = {ALPHA19:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT19 / "report.md").write_text("# Round 19 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round19 -->.*?<!-- end:round19 -->",
        lambda _: f"<!-- begin:round19 -->\n{body}\n<!-- end:round19 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
