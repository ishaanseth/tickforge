"""Tables for round 189 (docs/round189_plan.md): python scripts/round3/r189report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r189 import N_TESTS189, OUT189


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT189 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT189 / "gross.json").read_text())
    rows = ["| Frothy months | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2010 to December 2020: long Nifty futures while the month's "
            "share of locked upper closes is at or below the median of the 24 before, flat or "
            "short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {0.05 / N_TESTS189:.6f}.")  # fmt: skip
    (OUT189 / "report.md").write_text(f"# Round 189 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round189 -->.*?<!-- end:round189 -->",
                             lambda _: f"<!-- begin:round189 -->\n{body}\n<!-- end:round189 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
