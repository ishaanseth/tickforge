"""Tables for round 173 (docs/round173_plan.md): python scripts/round3/r173report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r173 import N_TESTS173, OUT173


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT173 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT173 / "gross.json").read_text())
    rows = ["| Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['n']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years: monthly stock expiries July 2016 to December 2020. Round 173's book "
            "buys the n stock futures with the highest 12-1 month momentum and sells the n lowest, sizing the sides "
            "so that each side's weight times its mean 252-day beta is the same, beyond the market "
            "with the fit-year beta.")  # fmt: skip
    body += f" Nothing qualified, so nothing was tested; the bar would have been p below {0.05 / N_TESTS173:.6f}."
    (OUT173 / "report.md").write_text(f"# Round 173 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round173 -->.*?<!-- end:round173 -->",
                             lambda _: f"<!-- begin:round173 -->\n{body}\n<!-- end:round173 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
