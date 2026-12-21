"""Tables for round 223 (docs/round223_plan.md): python scripts/round3/r223report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r223 import ALPHA223, OUT223


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT223 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT223 / "gross.json").read_text())
    rows = ["| Wings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        rows.append(f"| {100 * f['x']:.0f}% | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {f['t_nw']:.2f} | "
                    f"{f['years_up']} of {f['years']} | {f['beta']:.2f} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on quarters ending March 2009 to December 2020: at the close after each "
            "March, June, September and December expiry, sell the Nifty put nearest the index less x and buy the call "
            "nearest the index plus x on the expiry three months later, held to expiry, per rupee of notional, beyond "
            "the market with the fit beta; each quarter's return is booked in its last month. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {ALPHA223:.6f}.")  # fmt: skip
    (OUT223 / "report.md").write_text(f"# Round 223 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round223 -->.*?<!-- end:round223 -->",
                             lambda _: f"<!-- begin:round223 -->\n{body}\n<!-- end:round223 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
