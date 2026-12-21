"""Tables for round 182 (docs/round182_plan.md): python scripts/round3/r182report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r182 import OUT182


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT182 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT182 / "gross.json").read_text())
    rows = ["| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['hold']} days | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years April 2013 to December 2020: long Nifty futures while FIIs' long share of "
            "stock futures, across all stocks, is above its median of the previous 250 file days, short "
            "otherwise, read every 5 or 20 file days and traded at the next close, beyond the market with the "
            "fit-year beta. No setting qualified, so the test years were not run.")  # fmt: skip
    (OUT182 / "report.md").write_text(f"# Round 182 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round182 -->.*?<!-- end:round182 -->",
                             lambda _: f"<!-- begin:round182 -->\n{body}\n<!-- end:round182 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
