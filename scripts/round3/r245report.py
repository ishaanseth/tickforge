"""Tables for round 245 (docs/round245_plan.md): python scripts/round3/r245report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r245 import ALPHA245, OUT245


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT245 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT245 / "gross.json").read_text())
    rows = ["| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['days']} days | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{f['t_nw']:.2f} | ".replace("-", "−") + f"{f['years_up']} of {f['years']} | {beta} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on expiries July 2016 to December 2020: sell the stock futures of companies "
            "with default or insolvency "
            "news in the last W days. Nothing qualified, so nothing was "
            f"tested; the bar would have been p below {ALPHA245:.6f}.")  # fmt: skip
    (OUT245 / "report.md").write_text(f"# Round 245 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round245 -->.*?<!-- end:round245 -->",
                             lambda _: f"<!-- begin:round245 -->\n{body}\n<!-- end:round245 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
