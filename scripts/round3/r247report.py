"""Tables for round 247 (docs/round247_plan.md): python scripts/round3/r247report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r247 import ALPHA247, OUT247


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT247 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT247 / "gross.json").read_text())
    rows = ["| Index | A year after costs | Before costs | Newey-West t | Years up | Qualifies? |",
            "|:---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    names = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        rows.append(f"| {names[f['symbol']]} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | {t} | "
                    f"{f['years_up']} of {f['years']} | {'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on July 2016 to December 2020 (25 scheduled RBI announcements): sell the "
            "nearest-expiry at-the-money straddle, delta-hedged, at the close before each announcement and buy it "
            "back at the close of the announcement day; months with no announcement count as zero. Nothing "
            f"qualified, so nothing was tested; the bar would have been p below {ALPHA247:.6f}.")  # fmt: skip
    (OUT247 / "report.md").write_text(f"# Round 247 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round247 -->.*?<!-- end:round247 -->",
                             lambda _: f"<!-- begin:round247 -->\n{body}\n<!-- end:round247 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
