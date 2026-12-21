"""Tables for round 236 (docs/round236_plan.md): python scripts/round3/r236report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r236 import ALPHA236, OUT236


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT236 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT236 / "gross.json").read_text())
    rows = ["| India VIX above | Beyond the market a year | Before costs | Newey-West t | Years up | Beta "
            "| Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        beta = f"{f['beta']:.2f}".replace("-", "−")
        cut = "its 24-month median" if f["q"] == 50 else "its 24-month 75th percentile"
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        rows.append(
            f"| {cut} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | {t} | "
            f"{f['years_up']} of {f['years']} | {beta} | {'yes' if f['qualifies'] else 'no'} |"
        )
    body = ("\n".join(rows) + "\n\nFit on January 2010 to December 2020: hold the Nifty Midcap 50 basket against a "
            "Nifty "
            "futures short after months ending with India VIX high, nothing otherwise, beyond the Nifty with "
            "the fit beta. Nothing qualified, "
            "so nothing was "
            f"tested; the bar would have been p below {ALPHA236:.6f}.")  # fmt: skip
    (OUT236 / "report.md").write_text(f"# Round 236 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round236 -->.*?<!-- end:round236 -->",
                             lambda _: f"<!-- begin:round236 -->\n{body}\n<!-- end:round236 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
