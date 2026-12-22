"""Tables for round 249 (docs/round249_plan.md): python scripts/round3/r249report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r249 import ALPHA249, OUT249


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT249 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT249 / "gross.json").read_text())
    rows = ["| Index | A year after costs | Before costs | Newey-West t | Years up | Qualifies? |",
            "|:---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    names = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        rows.append(f"| {names[f['symbol']]} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | {t} | "
                    f"{f['years_up']} of {f['years']} | {'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on July 2016 to December 2020 (35 scheduled Fed announcements): sell the "
            "nearest-expiry at-the-money straddle, delta-hedged, at the last Indian close on or before each "
            "announcement and buy it back at the next Indian close; months with no announcement count as zero. Nothing "
            f"qualified, so nothing was tested; the bar would have been p below {ALPHA249:.6f}.")  # fmt: skip
    (OUT249 / "report.md").write_text(f"# Round 249 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round249 -->.*?<!-- end:round249 -->",
                             lambda _: f"<!-- begin:round249 -->\n{body}\n<!-- end:round249 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
