"""Tables for round 224 (docs/round224_plan.md): python scripts/round3/r224report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r224 import ALPHA224, OUT224


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT224 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT224 / "gross.json").read_text())
    rows = ["| Wings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        rows.append(f"| {100 * f['x']:.0f}% | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {f['t_nw']:.2f} | "
                    f"{f['years_up']} of {f['years']} | {f['beta']:.2f} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on monthly expiries from January 2009 to December 2020: sell the Bank Nifty "
            "put nearest the index less x and buy the call nearest the index plus x at the close after each Nifty "
            "expiry, held to the Bank Nifty's monthly expiry, per rupee of notional, beyond the Bank Nifty with the "
            "fit beta. Nothing qualified, so nothing was tested; the bar would have been p below "
            f"{ALPHA224:.6f}.")  # fmt: skip
    (OUT224 / "report.md").write_text(f"# Round 224 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round224 -->.*?<!-- end:round224 -->",
                             lambda _: f"<!-- begin:round224 -->\n{body}\n<!-- end:round224 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
