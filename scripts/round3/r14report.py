"""Tables for round 14 (docs/round14_plan.md).

    python scripts/round3/r14report.py

Reads results/round14/*_fit.json and any *_test.json; writes results/round14/report.md and refreshes the
table between the `<!-- begin:round14 -->` and `<!-- end:round14 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r14 import ALPHA14, IDEAS14, LABELS14, N_TESTS14, OUT14

README = ROOT / "README.md"
MODE = {"long_short": "long or short", "long_flat": "long or flat"}


def read(name: str) -> dict[str, Any] | None:
    p = OUT14 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def setting(r: dict[str, Any]) -> str:
    span = f"median of {r['lookback']} days" if "lookback" in r else f"change over {r['window']} days"
    return f"{span}, {MODE[r['mode']]}"


def main() -> None:
    rows = [
        "| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|:---:|:---:|",
    ]
    for key in IDEAS14:
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        tested = read(f"{key}_test.json") is not None
        for r in fit["grid"]:
            rows.append(
                f"| {LABELS14[key]} | {setting(r)} | {pct(r['ann_return'])} | {num(r['t_nw'])} | "
                f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} | {'yes' if tested else 'no'} |"
            )
    note = (
        "Fit years only (3 Jan 2012 to 31 Dec 2018), Nifty futures rebalanced at each week's last close, net of "
        "round 5's costs and carry, monthly returns beyond the market. A setting qualifies with a Newey-West t of "
        "at least 2 and more than half its years up. No setting qualified, so no rule was run on 2019 to 2026; "
        f"the bar there would have been p below 0.05 / {N_TESTS14} = {ALPHA14:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT14 / "report.md").write_text("# Round 14 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round14 -->.*?<!-- end:round14 -->",
        lambda _: f"<!-- begin:round14 -->\n{body}\n<!-- end:round14 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
