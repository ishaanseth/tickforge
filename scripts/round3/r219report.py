"""Tables for round 219 (docs/round219_plan.md): python scripts/round3/r219report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r219 import ALPHA219, OUT219


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT219 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT219 / "gross.json").read_text())
    rows = ["| Wings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        rows.append(f"| {100 * f['x']:.0f}% | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {f['t_nw']:.2f} | "
                    f"{f['years_up']} of {f['years']} | {f['beta']:.2f} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on monthly expiries from January 2009 to December 2020: sell the Nifty put "
            "nearest the index less x and buy the call nearest the index plus x at the close after each expiry, "
            "held to expiry, per rupee of notional, beyond the market with the fit beta. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {ALPHA219:.6f}.")  # fmt: skip
    (OUT219 / "report.md").write_text(f"# Round 219 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round219 -->.*?<!-- end:round219 -->",
                             lambda _: f"<!-- begin:round219 -->\n{body}\n<!-- end:round219 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
