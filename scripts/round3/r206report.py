"""Tables for round 206 (docs/round206_plan.md): python scripts/round3/r206report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r206 import N_TESTS206, OUT206


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT206 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT206 / "gross.json").read_text())
    rows = ["| Heavy | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2015 to December 2020: long Nifty futures while the "
            "count of new listings over the last 6 months is at or below the median of the 24 readings before, flat or "
            "short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {0.05 / N_TESTS206:.6f}.")  # fmt: skip
    (OUT206 / "report.md").write_text(f"# Round 206 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round206 -->.*?<!-- end:round206 -->",
                             lambda _: f"<!-- begin:round206 -->\n{body}\n<!-- end:round206 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
