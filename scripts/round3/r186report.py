"""Tables for round 186 (docs/round186_plan.md): python scripts/round3/r186report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r186 import OUT186


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT186 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT186 / "gross.json").read_text())
    rows = ["| Held for | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        unit = "day" if f["hold"] == 1 else "days"
        rows.append(f"| {f['hold']} {unit} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | {ok} |")  # fmt: skip
    note = "" if any(f["qualifies"] for f in fit) else " No setting qualified, so the test years were not run."
    body = (
        "\n".join(rows) + "\n\nFit years January 2010 to December 2020: liquid NSE shares bought at the first "
        "close after a close locked at the top of their price band that is not itself locked, hedged with a Nifty "
        "futures short, held 5 or 20 file days, equal weights, beyond the market with the fit-year beta." + note
    )
    (OUT186 / "report.md").write_text(f"# Round 186 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round186 -->.*?<!-- end:round186 -->",
                             lambda _: f"<!-- begin:round186 -->\n{body}\n<!-- end:round186 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
