"""Tables for round 209 (docs/round209_plan.md): python scripts/round3/r209report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r209 import N_TESTS209, OUT209


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT209 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT209 / "gross.json").read_text())["grid"]
    rows = ["| Every (days) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['hold']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2017 to December 2020: long Nifty futures while round 208's "
            "implied correlation (carried over days with no F&O file) is above its 120-day median, short below, "
            "read every H days and traded at the next close. Nothing qualified, so nothing was tested; the bar "
            f"would have been p below {0.05 / N_TESTS209:.6f}.")  # fmt: skip
    (OUT209 / "report.md").write_text(f"# Round 209 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round209 -->.*?<!-- end:round209 -->",
                             lambda _: f"<!-- begin:round209 -->\n{body}\n<!-- end:round209 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
