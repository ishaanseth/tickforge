"""Tables for round 214 (docs/round214_plan.md): python scripts/round3/r214report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r214 import N_TESTS214, OUT214


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT214 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT214 / "gross.json").read_text())
    rows = ["| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        b = f"{f['beta']:.2f}".replace("-", "−")
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {b} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2010 to December 2020: long Nifty futures after months when the "
            "US 10-year yield less the 13-week bill yield was above its median of the previous 24 months, flat or "
            "short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so "
            f"nothing was tested; the bar would have been p below {0.05 / N_TESTS214:.6f}.")  # fmt: skip
    (OUT214 / "report.md").write_text(f"# Round 214 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round214 -->.*?<!-- end:round214 -->",
                             lambda _: f"<!-- begin:round214 -->\n{body}\n<!-- end:round214 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
