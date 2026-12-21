"""Tables for round 202 (docs/round202_plan.md): python scripts/round3/r202report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r202 import OUT202


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT202 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT202 / "gross.json").read_text())
    rows = ["| Held for | Beyond the market a year | Before costs | Newey-West t | Years up | "
            "Qualifies? |", "|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['hold']} days | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {ok} |")  # fmt: skip
    note = "" if any(f["qualifies"] for f in fit) else " No setting qualified, so the test years were not run."
    body = (
        "\n".join(rows) + "\n\nFit years 2010 to 2020: at each quarter's last month end, the 20 shares among the "
        "200 most traded that fell most over the quarter, bought at the next close against a Nifty futures short "
        "and sold 10 or 21 share-file days later, flat between, beyond the market with the fit-year beta." + note
    )
    (OUT202 / "report.md").write_text(f"# Round 202 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round202 -->.*?<!-- end:round202 -->",
                             lambda _: f"<!-- begin:round202 -->\n{body}\n<!-- end:round202 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
