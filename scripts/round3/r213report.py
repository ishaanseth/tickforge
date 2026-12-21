"""Tables for round 213 (docs/round213_plan.md): python scripts/round3/r213report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r213 import N_TESTS213, OUT213


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT213 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT213 / "gross.json").read_text())
    rows = ["| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2009 to December 2020: long Nifty futures while India's dollar "
            "return over the twelve months before the current month trailed the EEM ETF's, flat or short otherwise, "
            "read at a month's last close and traded at the next close. Before costs both settings had a t of 2.02, "
            "but after costs neither reached 2, so nothing was tested; the bar would have been p below "
            f"{0.05 / N_TESTS213:.6f}.")  # fmt: skip
    (OUT213 / "report.md").write_text(f"# Round 213 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round213 -->.*?<!-- end:round213 -->",
                             lambda _: f"<!-- begin:round213 -->\n{body}\n<!-- end:round213 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
