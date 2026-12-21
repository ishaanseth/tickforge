"""Tables for round 217 (docs/round217_plan.md): python scripts/round3/r217report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r217 import ALPHA217, OUT217


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    f = json.loads((OUT217 / "fit.json").read_text())["grid"][0]
    g = json.loads((OUT217 / "gross.json").read_text())[0]
    beta = f"{f['beta']:.2f}".replace("-", "−")
    body = (
        "| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |\n"
        "|---:|---:|---:|---:|---:|---:|:---:|\n"
        f"| {f['days']} days | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | {f['t_nw']:.2f} | "
        f"{f['years_up']} of {f['years']} | {beta} | {'yes' if f['qualifies'] else 'no'} |\n\n"
        "Fit on expiries July 2016 to December 2020 (the 30-day window failed the data check). Nothing qualified, so "
        f"nothing was tested; the bar would have been p below {ALPHA217:.6f}."
    )
    (OUT217 / "report.md").write_text(f"# Round 217 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round217 -->.*?<!-- end:round217 -->",
                             lambda _: f"<!-- begin:round217 -->\n{body}\n<!-- end:round217 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
