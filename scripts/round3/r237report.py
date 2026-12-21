"""Tables for round 237 (docs/round237_plan.md): python scripts/round3/r237report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r237 import ALPHA237, OUT237


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT237 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT237 / "gross.json").read_text())
    rows = ["| Nasdaq over (months) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta "
            "| Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['L']} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{f['t_nw']:.2f} | ".replace("-", "−") + f"{f['years_up']} of {f['years']} | {beta} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on January 2009 to December 2020: hold the Nifty IT basket against a Nifty "
            "futures short after months when the Nasdaq rose over the last L months, nothing otherwise, beyond the "
            "Nifty with the fit beta. Nothing qualified, "
            "so nothing was "
            f"tested; the bar would have been p below {ALPHA237:.6f}.")  # fmt: skip
    (OUT237 / "report.md").write_text(f"# Round 237 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round237 -->.*?<!-- end:round237 -->",
                             lambda _: f"<!-- begin:round237 -->\n{body}\n<!-- end:round237 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
