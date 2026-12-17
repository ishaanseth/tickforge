"""Tables for round 13 (docs/round13_plan.md).

    python scripts/round3/r13report.py

Reads results/round13/*_fit.json and any *_test.json; writes results/round13/report.md and refreshes the
table between the `<!-- begin:round13 -->` and `<!-- end:round13 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r13 import ALPHA13, IDEAS13, LABELS13, N_TESTS13, OUT13

README = ROOT / "README.md"


def read(name: str) -> dict[str, Any] | None:
    p = OUT13 / name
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
    for key in IDEAS13:
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        tested = read(f"{key}_test.json") is not None
        for r in fit["grid"]:
            setting = f"K = {r['k']}, " + ("weekly hedge" if r["hedge"] == "weekly" else "no hedge")
            rows.append(
                f"| {LABELS13[key]} | {setting} | {pct(r['ann_return'])} | {pct(r['raw_ann_return'])} | "
                f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} | "
                f"{'yes' if tested else 'no'} |"
            )
    note = (
        "Fit periods only (expiries July 2016 to December 2020), one return per monthly expiry, per rupee of "
        "notional on one side, net of every cost in the plan (round 12's). A setting qualifies with a Newey-West "
        "t of at least 2, more than half its years up and at most 10% of its periods skipped. No setting "
        "qualified, so no rule "
        f"was run on 2021 to 2026; the bar there would have been p below 0.05 / {N_TESTS13} = {ALPHA13:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT13 / "report.md").write_text("# Round 13 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round13 -->.*?<!-- end:round13 -->",
        lambda _: f"<!-- begin:round13 -->\n{body}\n<!-- end:round13 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
