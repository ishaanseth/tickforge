"""Tables for round 195 (docs/round195_plan.md): python scripts/round3/r195report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r195 import N_TESTS195, OUT195


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT195 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT195 / "gross.json").read_text())
    rows = ["| Down trend | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2008 to December 2020: long Nifty futures while the "
            "Supertrend (10-day ATR, multiple 3) is up, flat or "
            "short otherwise, read at each close and traded at the next close. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {0.05 / N_TESTS195:.6f}.")  # fmt: skip
    (OUT195 / "report.md").write_text(f"# Round 195 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round195 -->.*?<!-- end:round195 -->",
                             lambda _: f"<!-- begin:round195 -->\n{body}\n<!-- end:round195 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
