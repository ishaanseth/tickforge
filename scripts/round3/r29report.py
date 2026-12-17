"""Table for round 29 (docs/round29_plan.md).

    python scripts/round3/r29report.py

Reads results/round29/rollover_fit.json, gross.json and rollover_test.json; writes results/round29/report.md and
refreshes the table between the `<!-- begin:round29 -->` and `<!-- end:round29 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r29 import ALPHA29, N_TESTS29, OUT29

README = ROOT / "README.md"
SIDES = {"high": "Buy rolled over most", "low": "Buy rolled over least"}


def read(name: str) -> Any:
    p = OUT29 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    fit = read("rollover_fit.json")
    gross = {(g["side"], int(g["n"])): g for g in read("gross.json")}
    done = read("rollover_test.json")
    tested_rule = None if done is None else done["rule"]
    rows = [
        "| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped |"
        " Qualifies? | Tested? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for r in fit["grid"]:
        was_tested = tested_rule == {"side": r["side"], "n": r["n"]}
        rows.append(
            f"| 93. Rollover above its usual | {SIDES[r['side']]}, N = {r['n']} | {pct(r['ann_return'])} | "
            f"{pct(gross[(r['side'], int(r['n']))]['ann_return_before_costs'])} | {num(r['t_nw'])} | "
            f"{r['years_up']} of {r['years']} | {r['skipped']} of {r['months']} | "
            f"{'yes' if r['qualifies'] else 'no'} | {'yes' if was_tested else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's book: each stock future's rollover on "
        "expiry day (open interest in later contracts over all of it) less its mean on the 3 expiries before; buy "
        "the N highest and sell the N lowest, or the reverse, in equal rupees, net of round 10's costs. A setting "
        "qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods "
        "skipped; the qualifier with the highest Sharpe ratio was frozen and tested once."
    )
    test = read("rollover_test.json")
    if test is not None:
        ck = test["checks"]

        def line(label: str, x: dict[str, Any]) -> str:
            return f"| {label} | {pct(x['ann_return'])} | {x['p_one_sided']:.2f} | {x['years_up']} of {x['years']} |"

        rule = f"{SIDES[test['rule']['side']].lower()}, N = {test['rule']['n']}"
        rows2 = [
            "| Expiries | Beyond the market a year | p (one-sided) | Years up |",
            "|---|---:|---:|---:|",
            f"| **2021 to 2026 (the test)** | **{pct(test['ann_return'])}** | {test['p_one_sided']:.2f} | "
            f"{test['years_up']} of {test['years']} |",
            line("2021 to 2023", ck["2021_2023"]),
            line("2024 on", ck["2024_on"]),
            line("2021 to 2026 at twice the costs", ck["double_costs"]),
            line("Bought side less the market", ck["long_side_vs_market"]),
            line("Sold side: the market less the futures sold", ck["short_side_vs_market"]),
        ]
        note += (
            f"\n\nThe test of the frozen rule ({rule}, market beta {num(test['beta'])} from the fit years):\n\n"
            + "\n".join(rows2)
            + f"\n\nBar: p below 0.05 / {N_TESTS29} = {ALPHA29:.6f}. Passes: {'yes' if test['passes'] else 'no'}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT29 / "report.md").write_text("# Round 29 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round29 -->.*?<!-- end:round29 -->",
        lambda _: f"<!-- begin:round29 -->\n{body}\n<!-- end:round29 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
