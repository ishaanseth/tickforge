"""Tables for round 239 (docs/round239_plan.md): python scripts/round3/r239report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r239 import ALPHA239, OUT239


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT239 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT239 / "gross.json").read_text())
    rows = ["| Brent over (months) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta "
            "| Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['L']} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{f['t_nw']:.2f} | ".replace("-", "−") + f"{f['years_up']} of {f['years']} | {beta} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on January 2009 to December 2020: hold the Nifty Auto basket against a Nifty "
            "futures short after months when Brent fell over the last L months, nothing otherwise, beyond the "
            "Nifty with the fit beta. Nothing qualified, "
            "so nothing was "
            f"tested; the bar would have been p below {ALPHA239:.6f}.")  # fmt: skip
    (OUT239 / "report.md").write_text(f"# Round 239 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round239 -->.*?<!-- end:round239 -->",
                             lambda _: f"<!-- begin:round239 -->\n{body}\n<!-- end:round239 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
