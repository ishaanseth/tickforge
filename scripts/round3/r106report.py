"""Tables for round 106 (docs/round106_plan.md): python scripts/round3/r106report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r106 import ALPHA106, OUT106

NAMES = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}


def body() -> str:
    fit = json.loads((OUT106 / "fit.json").read_text())["grid"]
    gross = {g["symbol"]: g for g in json.loads((OUT106 / "gross.json").read_text())["grid"]}
    rows = [
        "| Idea | Index | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in fit:
        g = gross[r["symbol"]]
        rows.append(f"| 193. Straddles sold over weekends | {NAMES[r['symbol']]} | {_pct(r['ann_return'])} | "
                    f"{_pct(g['ann_return'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                    f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    return ("\n".join(rows) + "\n\nFit years: July 2016 to December 2020, nights of 3 or more calendar days only, "
            "each night's profit in index points over the future's close, summed by month. A setting qualifies with a "
            "Newey-West t of at least 2 and more than half its years up. Nothing qualified, so nothing was tested; "
            f"the bar would have been p below {ALPHA106:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT106 / "report.md").write_text(f"# Round 106 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round106 -->\n{b}\n<!-- end:round106 -->"
    readme.write_text(re.sub(r"<!-- begin:round106 -->.*?<!-- end:round106 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
