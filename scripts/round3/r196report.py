"""Tables for round 196 (docs/round196_plan.md): python scripts/round3/r196report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r196 import N_TESTS196, OUT196


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT196 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT196 / "gross.json").read_text())
    rows = ["| In below | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['entry']:.0f} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2008 to December 2020: long Nifty futures from a close with the "
            "Nifty's 2-day RSI below the threshold until a close with it above 70, flat otherwise, traded at the next "
            "close. Nothing qualified, so nothing was tested; the bar would have been p below "
            f"{0.05 / N_TESTS196:.6f}.")  # fmt: skip
    (OUT196 / "report.md").write_text(f"# Round 196 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round196 -->.*?<!-- end:round196 -->",
                             lambda _: f"<!-- begin:round196 -->\n{body}\n<!-- end:round196 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
