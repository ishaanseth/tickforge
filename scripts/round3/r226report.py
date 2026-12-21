"""Tables for round 226 (docs/round226_plan.md): python scripts/round3/r226report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r226 import ALPHA226, OUT226


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT226 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT226 / "gross.json").read_text())
    rows = ["| Wings | Beyond the markets a year | Before costs | Newey-West t | Years up | Betas (Nifty, Bank Nifty) "
            "| Qualifies? |", "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        rows.append(f"| {100 * f['x']:.0f}% | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{f['t_nw']:.2f} | {f['years_up']} of {f['years']} | {f['beta_nifty']:.2f}, "
                    f"{f['beta_bank']:.2f} | {'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on monthly expiries from January 2009 to December 2020: half a rupee of "
            "notional in round 219's Nifty trade and half in round 224's Bank Nifty trade (put x below sold, call x "
            "above bought), each beyond its own index with its own fit beta. Nothing qualified, so nothing was "
            f"tested; the bar would have been p below {ALPHA226:.6f}.")  # fmt: skip
    (OUT226 / "report.md").write_text(f"# Round 226 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round226 -->.*?<!-- end:round226 -->",
                             lambda _: f"<!-- begin:round226 -->\n{body}\n<!-- end:round226 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
