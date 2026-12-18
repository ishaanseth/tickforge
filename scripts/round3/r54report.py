"""Table for round 54 (docs/round54_plan.md).

    python scripts/round3/r54report.py

Reads results/round54/fit.json, gross.json and data_check.json; writes results/round54/report.md and refreshes the
table between the `<!-- begin:round54 -->` and `<!-- end:round54 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r54 import ALPHA54, N_TESTS54, OUT54

README = ROOT / "README.md"
NAMES = {"last_year": "Paid a year earlier", "two_years": "Paid one and two years earlier"}


def read(name: str) -> Any:
    p = OUT54 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    gross = {g["variant"]: g["ann_return_before_costs"] for g in read("gross.json")}
    check = read("data_check.json")
    rows = [
        "| Idea | Shares held | Return a year | Before costs | Newey-West t | Years up | Skipped | Mean held | "
        "Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("fit.json")["grid"]:
        rows.append(
            f"| 118. Dividend month | {NAMES[r['variant']]} | {pct(r['ann_return'])} | {pct(gross[r['variant']])} | "
            f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {r['skipped']} of {r['months']} | "
            f"{r['mean_held']:.1f} | {'yes' if r['qualifies'] else 'no'} |"
        )
    note = (
        "Fit years only (expiries July 2016 to December 2020), round 10's monthly periods. Each period buys the "
        "stock futures of every share that went ex-dividend in the same calendar window a year earlier (or both one "
        "and two years earlier), in equal rupees, and sells Nifty futures of the same value; a period with fewer "
        "than 5 such shares is skipped and counts as zero. Returns are net of round 10's stock futures costs and "
        "Nifty futures costs, with no market adjustment. Yahoo had a dividend history for "
        f"{check['with_yahoo_history']} of the {check['futures_symbols_in_fit']} futures symbols in the fit years. "
        "A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of "
        "periods skipped; the data check showed that neither setting could, and neither did. Round 54 ran nothing "
        f"from 2021; the bar there would have been p below 0.05 / {N_TESTS54} = {ALPHA54:.6f}."
    )
    body = "\n".join(rows) + "\n\n" + note
    (OUT54 / "report.md").write_text("# Round 54 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round54 -->.*?<!-- end:round54 -->",
        lambda _: f"<!-- begin:round54 -->\n{body}\n<!-- end:round54 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
