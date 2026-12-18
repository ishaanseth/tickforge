"""Table for rounds 41 and 42 (docs/round41_plan.md, docs/round42_plan.md).

    python scripts/round3/r41report.py

Reads results/round41/basis_fit.json, gross.json and data_check.json and results/round42/cheap_basis_fit.json;
writes results/round41/report.md and refreshes the table between the `<!-- begin:round41 -->` and
`<!-- end:round41 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from r3common import ROOT
from r41 import OUT41
from r42 import ALPHA42, N_TESTS42, OUT42

README = ROOT / "README.md"


def read(path: Path) -> Any:
    return json.loads(path.read_text()) if path.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    check = read(OUT41 / "data_check.json")
    gross = {g["n"]: g["ann_return_before_costs"] for g in read(OUT41 / "gross.json")}
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for label, path, sign in (
        ("105. Buy dear futures, sell cheap ones", OUT41 / "basis_fit.json", 1.0),
        ("106. Buy cheap futures, sell dear ones (chosen after 105's fit)", OUT42 / "cheap_basis_fit.json", -1.0),
    ):
        for r in read(path)["grid"]:
            rows.append(
                f"| {label} | N = {r['n']} | {pct(r['ann_return'])} | {pct(sign * gross[r['n']])} | "
                f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |"
            )
    tested = read(OUT42 / "cheap_basis_test.json") is not None
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, score "
        "each stock future by the log of its next contract's price over its share's close, then buy the N with one "
        "end of the score and sell the N with the other until the next expiry, beyond the market. "
        f"The data check found the share's close for {100 * check['found_share']:.0f}% of the futures and dropped "
        f"{100 * check['dropped_share']:.1f}% of the scores as beyond ±5%. Before costs, idea 106 is idea 105 "
        "reversed. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. "
    )
    if tested:
        note += "A setting of idea 106 qualified and was tested once on 2021 onwards; see the JSON beside the report."
    else:
        note += (
            "No setting qualified, so neither round ran anything from 2021; the bar there would have been "
            f"p below 0.05 / {N_TESTS42} = {ALPHA42:.6f}."
        )
    body = "\n".join(rows) + "\n\n" + note
    (OUT41 / "report.md").write_text("# Rounds 41 and 42 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round41 -->.*?<!-- end:round41 -->",
        lambda _: f"<!-- begin:round41 -->\n{body}\n<!-- end:round41 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
