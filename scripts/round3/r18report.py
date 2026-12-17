"""Table for round 17 (docs/round18_plan.md).

    python scripts/round3/r18report.py

Reads results/round18/*_fit.json and any *_test.json; writes results/round18/report.md and refreshes the
table between the `<!-- begin:round18 -->` and `<!-- end:round18 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r18 import ALPHA18, IDEAS18, LABELS18, N_TESTS18, OUT18

README = ROOT / "README.md"


def read(name: str) -> dict[str, Any] | None:
    p = OUT18 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def setting(r: dict[str, Any]) -> str:
    return f"last {r.get('window', 20)} days, N = {r['n']}"


def main() -> None:
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|:---:|:---:|",
    ]
    for key in IDEAS18:
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        tested = read(f"{key}_test.json") is not None
        for r in fit["grid"]:
            rows.append(
                f"| {LABELS18[key]} | {setting(r)} | {pct(r['ann_return'])} | {pct(r['before_costs'])} | "
                f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} | "
                f"{'yes' if tested else 'no'} |"
            )
    note = (
        "Fit years only (2009 to 2016), round 8's book: the N chosen"
        " shares among the 200 most traded, bought in equal weights against a short in Nifty, net of round "
        "8's costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No "
        f"setting qualified, so no rule was run from 2017; the bar there would have been p below 0.05 / {N_TESTS18} "
        f"= {ALPHA18:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT18 / "report.md").write_text("# Round 18 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round18 -->.*?<!-- end:round18 -->",
        lambda _: f"<!-- begin:round18 -->\n{body}\n<!-- end:round18 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
