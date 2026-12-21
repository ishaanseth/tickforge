"""Tables for round 147 (docs/round147_plan.md): python scripts/round3/r147report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r147 import N_TESTS147, OUT147


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT147 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT147 / "gross.json").read_text())
    rows = ["| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['hold']} days | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {f['beta']:.2f} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years April 2013 to December 2020: long Nifty futures while proprietary desks' "
            "long share of index futures is above its median of the previous 250 file days, short below, read every "
            "5 or 20 file days and traded at the next close. Nothing qualified, so nothing was tested; the bar would "
            f"have been p below {0.05 / N_TESTS147:.6f}.")  # fmt: skip
    (OUT147 / "report.md").write_text(f"# Round 147 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round147 -->.*?<!-- end:round147 -->",
                             lambda _: f"<!-- begin:round147 -->\n{body}\n<!-- end:round147 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
