"""Tables for round 201 (docs/round201_plan.md): python scripts/round3/r201report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r201 import OUT201


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT201 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT201 / "gross.json").read_text())
    rows = ["| Futures bought | Beyond the market a year | Before costs | Newey-West t | Years up | "
            "Qualifies? |", "|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['n']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {ok} |")  # fmt: skip
    note = "" if any(f["qualifies"] for f in fit) else " No setting qualified, so the test years were not run."
    body = (
        "\n".join(rows) + "\n\nFit months July 2016 to December 2020: at each month's last F&O file day, the "
        "futures of the N shares that fell most over the month, bought at the next close and sold five file days "
        "later against a Nifty futures short, beyond the market with the fit-year beta." + note
    )
    (OUT201 / "report.md").write_text(f"# Round 201 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round201 -->.*?<!-- end:round201 -->",
                             lambda _: f"<!-- begin:round201 -->\n{body}\n<!-- end:round201 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
