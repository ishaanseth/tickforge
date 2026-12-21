"""Tables for round 162 (docs/round162_plan.md): python scripts/round3/r162report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r162 import N_TESTS162, OUT162


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT162 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT162 / "gross.json").read_text())
    rows = ["| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Turnover a year | "
            "Qualifies? |", "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['n']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {f['turnover']:.1f}x | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2010 to December 2020: round 8's book of the 200 most traded "
            "NSE shares, the N with the lowest 3-day reaction around their biggest trading day bought at the close "
            "after each month end against a short in Nifty futures, beyond the market with the fit-year beta. "
            "Turnover is the one-way share of capital traded a year. Nothing qualified, so nothing was tested; the "
            f"bar would have been p below {0.05 / N_TESTS162:.6f}.")  # fmt: skip
    (OUT162 / "report.md").write_text(f"# Round 162 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round162 -->.*?<!-- end:round162 -->",
                             lambda _: f"<!-- begin:round162 -->\n{body}\n<!-- end:round162 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
