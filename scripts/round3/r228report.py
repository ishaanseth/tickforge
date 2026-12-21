"""Tables for round 228 (docs/round228_plan.md): python scripts/round3/r228report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r228 import ALPHA228, OUT228


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT228 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT228 / "gross.json").read_text())
    rows = ["| Reports, sectors | Beyond the market a year | Before costs | Newey-West t | Years up | Beta "
            "| Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['f']}, {f['k']} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{f['t_nw']:.2f} | ".replace("-", "−") + f"{f['years_up']} of {f['years']} | {beta} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on January 2016 to December 2020: hold the k sectors with the most foreign net "
            "buying over "
            "the last F NSDL reports, against Nifty futures, beyond the Nifty with the fit beta. Nothing qualified, "
            "so nothing was "
            f"tested; the bar would have been p below {ALPHA228:.6f}.")  # fmt: skip
    (OUT228 / "report.md").write_text(f"# Round 228 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round228 -->.*?<!-- end:round228 -->",
                             lambda _: f"<!-- begin:round228 -->\n{body}\n<!-- end:round228 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
