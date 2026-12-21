"""Tables for round 221 (docs/round221_plan.md): python scripts/round3/r221report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r221 import ALPHA221, OUT221


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT221 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT221 / "gross.json").read_text())
    rows = ["| Long leg | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['long']:g} straddle | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | "
                    f"{f['years_up']} of {f['years']} | {f['beta']:.2f} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit on monthly expiries from January 2009 to December 2020: sell the near "
            "at-the-money Nifty straddle at the close after each expiry, settled at expiry, and buy one or half a "
            "straddle on the following expiry at its own at-the-money strike, sold at the close after the near "
            "expiry; per rupee of notional, beyond the market with the fit beta. Nothing qualified, so nothing was "
            f"tested; the bar would have been p below {ALPHA221:.6f}.")  # fmt: skip
    (OUT221 / "report.md").write_text(f"# Round 221 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round221 -->.*?<!-- end:round221 -->",
                             lambda _: f"<!-- begin:round221 -->\n{body}\n<!-- end:round221 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
