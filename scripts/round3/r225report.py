"""Tables for round 225 (docs/round225_plan.md): python scripts/round3/r225report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r225 import ALPHA225, OUT225


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT225 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT225 / "gross.json").read_text())
    rows = ["| Predicted from | Beyond the market a year | Before costs | Newey-West t | Years up | Beta "
            "| Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        when = "a year" if f["lag"] == 364 else "a quarter"
        rows.append(f"| {when} earlier | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{f['t_nw']:.2f} | {f['years_up']} of {f['years']} | {beta} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on expiries April 2017 to December 2020: buy, in equal rupees, the stock futures of "
            "shares whose "
            "results are due before the next expiry, judged beyond the market with the fit beta. Nothing qualified, "
            f"so nothing was tested; the bar would have been p below {ALPHA225:.6f}.")  # fmt: skip
    (OUT225 / "report.md").write_text(f"# Round 225 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round225 -->.*?<!-- end:round225 -->",
                             lambda _: f"<!-- begin:round225 -->\n{body}\n<!-- end:round225 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
