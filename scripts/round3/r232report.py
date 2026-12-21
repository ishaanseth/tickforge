"""Tables for round 232 (docs/round232_plan.md): python scripts/round3/r232report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r232 import N_TESTS232, OUT232


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT232 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT232 / "gross.json").read_text())
    rows = ["| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2009 to December 2020: long Nifty futures in results-season "
            "months "
            "(January, February, April, May, July, August, October, November), flat or short in the other four, "
            "read at the month before's last close and traded at the next close. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {0.05 / N_TESTS232:.6f}.")  # fmt: skip
    (OUT232 / "report.md").write_text(f"# Round 232 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round232 -->.*?<!-- end:round232 -->",
                             lambda _: f"<!-- begin:round232 -->\n{body}\n<!-- end:round232 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
