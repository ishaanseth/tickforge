"""Tables for round 246 (docs/round246_plan.md): python scripts/round3/r246report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r246 import ALPHA246, OUT246


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT246 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT246 / "gross.json").read_text())
    rows = ["| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['days']} days | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{f['t_nw']:.2f} | ".replace("-", "−") + f"{f['years_up']} of {f['years']} | {beta} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on expiries July 2016 to December 2020: buy the stock futures of companies "
            "with stock split or bonus "
            "news in the last W days. Nothing qualified, so nothing was "
            f"tested; the bar would have been p below {ALPHA246:.6f}. Held shares with a period return below "
            f"−25%: {len(fit[0]['big_losses'])} for 180 days and {len(fit[1]['big_losses'])} for 365 days, listed in "
            "`results/round246/fit.json`.")  # fmt: skip
    (OUT246 / "report.md").write_text(f"# Round 246 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round246 -->.*?<!-- end:round246 -->",
                             lambda _: f"<!-- begin:round246 -->\n{body}\n<!-- end:round246 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
