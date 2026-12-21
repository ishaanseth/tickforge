"""Tables for round 164 (docs/round164_plan.md): python scripts/round3/r164report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r164 import N_TESTS164, OUT164


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT164 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT164 / "gross.json").read_text())
    rows = ["| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Turnover a year | "
            "Qualifies? |", "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['n']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {f['turnover']:.1f}x | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2010 to December 2020: round 8's book of the 200 most traded "
            "NSE shares, the N whose heaviest trading day in the last 63 was the least unusual bought at the close "
            "after each month end against a short in Nifty futures, beyond the market with the fit-year beta. "
            "Turnover is the one-way share of capital traded a year. Nothing qualified, so nothing was tested; the "
            f"bar would have been p below {0.05 / N_TESTS164:.6f}.")  # fmt: skip
    (OUT164 / "report.md").write_text(f"# Round 164 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round164 -->.*?<!-- end:round164 -->",
                             lambda _: f"<!-- begin:round164 -->\n{body}\n<!-- end:round164 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
