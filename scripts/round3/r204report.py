"""Tables for round 204 (docs/round204_plan.md): python scripts/round3/r204report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r204 import N_TESTS204, OUT204


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT204 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT204 / "gross.json").read_text())
    rows = ["| Low flows | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2011 to December 2020: long Nifty futures while the "
            "20-day sum of FPI daily debt flows is above the median of the previous 250, flat or "
            "short otherwise, read every 20 trading days and traded at the next close. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {0.05 / N_TESTS204:.6f}.")  # fmt: skip
    (OUT204 / "report.md").write_text(f"# Round 204 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round204 -->.*?<!-- end:round204 -->",
                             lambda _: f"<!-- begin:round204 -->\n{body}\n<!-- end:round204 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
