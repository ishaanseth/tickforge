"""Tables for round 235 (docs/round235_plan.md): python scripts/round3/r235report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r235 import ALPHA235, OUT235


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT235 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT235 / "gross.json").read_text())
    rows = ["| Foreign flow below | Beyond the market a year | Before costs | Newey-West t | Years up | Beta "
            "| Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        cut = "its 24-month median" if f["cut"] == "median" else "zero"
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        rows.append(
            f"| {cut} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | {t} | "
            f"{f['years_up']} of {f['years']} | {beta} | {'yes' if f['qualifies'] else 'no'} |"
        )
    body = ("\n".join(rows) + "\n\nFit on January 2012 to December 2020: hold the Nifty Next 50 basket against a Nifty "
            "futures short after months of low foreign equity buying, nothing otherwise, beyond the Nifty with "
            "the fit beta. Nothing qualified, "
            "so nothing was "
            f"tested; the bar would have been p below {ALPHA235:.6f}.")  # fmt: skip
    (OUT235 / "report.md").write_text(f"# Round 235 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round235 -->.*?<!-- end:round235 -->",
                             lambda _: f"<!-- begin:round235 -->\n{body}\n<!-- end:round235 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
