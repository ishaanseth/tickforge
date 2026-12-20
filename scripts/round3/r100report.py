"""Tables for round 100 (docs/round100_plan.md): python scripts/round3/r100report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r100 import N_TESTS100, OUT100

if __name__ == "__main__":
    fit = json.loads((OUT100 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT100 / "gross.json").read_text())["grid"]
    head = "| Idea | Straddles sold | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |"
    rows = [head,
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        rows.append(f"| 187. Straddles on attention shocks | {f['k']} | {_pct(f['ann_return'])} | "
                    f"{_pct(g['ann_return'])} | {_num(f['t_nw'])} | {f['years_up']} of {f['years']} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = "\n".join(rows) + (
        "\n\nFit years: monthly stock expiries July 2016 to December 2020, round 12's delta-hedged short at-the-money "
        "straddles sold at the close after each expiry on the shares with the biggest Wikipedia attention shocks in "
        "the whole UTC days before it, with round 12's costs, beyond the market as round 12 measures it. A setting "
        "qualifies with a Newey-West t of at least 2 and more than half its years up. Nothing qualified, so nothing "
        f"was tested; the bar would have been p below {0.05 / N_TESTS100:.6f}."
    )
    (OUT100 / "report.md").write_text(f"# Round 100 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round100 -->\n{body}\n<!-- end:round100 -->"
    readme.write_text(re.sub(r"<!-- begin:round100 -->.*?<!-- end:round100 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
