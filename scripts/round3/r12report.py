"""Tables for round 12 (docs/round12_plan.md).

    python scripts/round3/r12report.py

Reads results/round12/*_fit.json and any *_test.json; writes results/round12/report.md and refreshes the
table between the `<!-- begin:round12 -->` and `<!-- end:round12 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r12 import ALPHA12, IDEAS12, LABELS12, N_TESTS12, OUT12

README = ROOT / "README.md"


def read(name: str) -> dict[str, Any] | None:
    p = OUT12 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    rows = [
        "| Idea | Setting | Beyond the market a year | Before the market adjustment | Newey-West t | Years up | "
        "Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|:---:|:---:|",
    ]
    for key in IDEAS12:
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        tested = read(f"{key}_test.json") is not None
        for r in fit["grid"]:
            setting = ", ".join(f"{k.upper()} = {r[k]}" for k in IDEAS12[key].grid[0])
            rows.append(
                f"| {LABELS12[key]} | {setting} | {pct(r['ann_return'])} | {pct(r['raw_ann_return'])} | "
                f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} | "
                f"{'yes' if tested else 'no'} |"
            )
    note = (
        "Fit periods only (expiries July 2016 to December 2020), one return per monthly expiry, per rupee of "
        "notional on one side, net of every cost in the plan. A setting qualifies with a Newey-West t of at least "
        "2, more than half its years up and at most 10% of its periods skipped. No setting qualified, so no rule "
        f"was run on 2021 to 2026; the bar there would have been p below 0.05 / {N_TESTS12} = {ALPHA12:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT12 / "report.md").write_text("# Round 12 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round12 -->.*?<!-- end:round12 -->",
        lambda _: f"<!-- begin:round12 -->\n{body}\n<!-- end:round12 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
