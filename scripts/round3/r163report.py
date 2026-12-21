"""Tables for round 163 (docs/round163_plan.md): python scripts/round3/r163report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r163 import N_TESTS163, OUT163


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT163 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT163 / "gross.json").read_text())
    rows = ["| Futures sold | Beyond the market a year | Before costs | Newey-West t | Years up | "
            "Qualifies? |", "|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['n']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years: monthly stock expiries July 2016 to December 2020. Round 20's book "
            "sells the n stock futures whose shares had the largest abnormal trading day in the last 63 share-file "
            "days and buys Nifty futures of the same total, beyond the market with the fit-year beta. Nothing "
            f"qualified, so nothing was tested; the bar would have been p below {0.05 / N_TESTS163:.6f}.")  # fmt: skip
    (OUT163 / "report.md").write_text(f"# Round 163 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round163 -->.*?<!-- end:round163 -->",
                             lambda _: f"<!-- begin:round163 -->\n{body}\n<!-- end:round163 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
