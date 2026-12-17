"""Table for round 17 (docs/round17_plan.md).

    python scripts/round3/r17report.py

Reads results/round17/*_fit.json and any *_test.json; writes results/round17/report.md and refreshes the
table between the `<!-- begin:round17 -->` and `<!-- end:round17 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r17 import ALPHA17, DROPPED17, IDEAS17, LABELS17, N_TESTS17, OUT17

README = ROOT / "README.md"


def read(name: str) -> dict[str, Any] | None:
    p = OUT17 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def setting(r: dict[str, Any]) -> str:
    return (f"{r['back']} year{'s' if r['back'] > 1 else ''} back, " if "back" in r else "") + f"N = {r['n']}"


def main() -> None:
    rows = [
        "| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|:---:|:---:|",
    ]
    for key in IDEAS17:
        if key in DROPPED17:
            rows.append(f"| {LABELS17[key]} | dropped at the data check | | | | no | no |")
            continue
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        tested = read(f"{key}_test.json") is not None
        for r in fit["grid"]:
            rows.append(
                f"| {LABELS17[key]} | {setting(r)} | {pct(r['ann_return'])} | {num(r['t_nw'])} | "
                f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
            )
    note = (
        "Fit years only (2009 to 2016; settings that look 5 years back start in November 2010), round 8's book: the "
        "N chosen shares among the 200 most traded, bought in equal weights against a short in Nifty, net of round "
        "8's costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No "
        f"setting qualified, so no rule was run from 2017; the bar there would have been p below 0.05 / {N_TESTS17} "
        f"= {ALPHA17:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT17 / "report.md").write_text("# Round 17 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round17 -->.*?<!-- end:round17 -->",
        lambda _: f"<!-- begin:round17 -->\n{body}\n<!-- end:round17 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
