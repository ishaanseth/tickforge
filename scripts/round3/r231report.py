"""Tables for round 231 (docs/round231_plan.md): python scripts/round3/r231report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r231 import N_TESTS231, OUT231


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT231 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT231 / "gross.json").read_text())
    rows = ["| Weeks before | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['dt']} | {pct(f['ann_return'])} | {pct(g['ann_return_before_costs'])} | {t} | "
                    f"{f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years June 2016 to December 2020: short Nifty futures after weeks when English "
            "Wikipedia views of the F&O companies' pages were above their mean of the previous weeks, long "
            "otherwise, read at a week's last close and traded at the next close. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {0.05 / N_TESTS231:.6f}.")  # fmt: skip
    (OUT231 / "report.md").write_text(f"# Round 231 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round231 -->.*?<!-- end:round231 -->",
                             lambda _: f"<!-- begin:round231 -->\n{body}\n<!-- end:round231 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
