"""Tables for round 191 (docs/round191_plan.md): python scripts/round3/r191report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r191 import OUT191


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT191 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT191 / "gross.json").read_text())
    rows = ["| Percentile | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['q']}th | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | {ok} |")  # fmt: skip
    note = "" if any(f["qualifies"] for f in fit) else " No setting qualified, so the test years were not run."
    body = (
        "\n".join(rows) + "\n\nFit years January 2011 to December 2020: every 5 trading days, short Nifty "
        "futures while the sum of FPIs' last 5 reported daily net equity flows is above the given percentile of "
        "the previous 250 sums, long while below the mirror percentile, flat between, traded at the next close, "
        "beyond the market with the fit-year beta." + note
    )
    (OUT191 / "report.md").write_text(f"# Round 191 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round191 -->.*?<!-- end:round191 -->",
                             lambda _: f"<!-- begin:round191 -->\n{body}\n<!-- end:round191 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
