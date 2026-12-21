"""Tables for round 183 (docs/round183_plan.md): python scripts/round3/r183report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r183 import OUT183


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT183 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT183 / "gross.json").read_text())
    rows = ["| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        unit = "day" if f["hold"] == 1 else "days"
        rows.append(f"| {f['hold']} {unit} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | {ok} |")  # fmt: skip
    note = "" if any(f["qualifies"] for f in fit) else " No setting qualified, so the test years were not run."
    body = ("\n".join(rows) + "\n\nFit years January 2011 to December 2020: long Nifty futures while the "
            "sum of FPIs' last 5 reported daily net equity flows is above its median of the previous 250 days, "
            "short otherwise, read every 1 or 5 trading days and traded at the next close, "
            "beyond the market with the fit-year beta." + note)  # fmt: skip
    (OUT183 / "report.md").write_text(f"# Round 183 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round183 -->.*?<!-- end:round183 -->",
                             lambda _: f"<!-- begin:round183 -->\n{body}\n<!-- end:round183 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
