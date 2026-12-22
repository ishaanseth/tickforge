"""Tables for round 248 (docs/round248_plan.md): python scripts/round3/r248report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r248 import ALPHA248, OUT248


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT248 / "fit.json").read_text())
    gross = json.loads((OUT248 / "gross.json").read_text())
    head = "| Results predicted from | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |"
    rows = [head, "|:---|---:|---:|---:|---:|:---:|"]
    names = {364: "a year before", 91: "a quarter before"}
    for f, g in zip(fit["grid"], gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {names[f['lag']]} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | "
                    f"{num(f['t_nw'])} | {f['years_up']} of {f['years']} | {ok} |")  # fmt: skip
    b = fit["round12_same_window"]
    body = ("\n".join(rows) + "\n\nFit on expiries April 2017 to December 2020: sell round 12's hedged straddles on "
            "the 50 stocks with the most option open interest, leaving out those whose results GDELT news predicts "
            f"in the period. Round 12's book without the exclusion made {pct(b['ann_return'])} a year beyond the "
            f"market on the same window (t {num(b['t_nw'])}). Nothing qualified, so nothing was tested; the bar "
            f"would have been p below {ALPHA248:.6f}.")  # fmt: skip
    (OUT248 / "report.md").write_text(f"# Round 248 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round248 -->.*?<!-- end:round248 -->",
                             lambda _: f"<!-- begin:round248 -->\n{body}\n<!-- end:round248 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
