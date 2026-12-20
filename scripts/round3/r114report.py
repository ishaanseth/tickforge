"""Tables for round 114 (docs/round114_plan.md): python scripts/round3/r114report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r114 import ALPHA114, OUT114

NAMES = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}


def body() -> str:
    fit = json.loads((OUT114 / "fit.json").read_text())["grid"]
    gross = {g["symbol"]: g for g in json.loads((OUT114 / "gross.json").read_text())["grid"]}
    rows = [
        "| Idea | Index | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
    ]
    for r in fit:
        g = gross[r["symbol"]]
        rows.append(f"| 201. Straddles sold at expiry-day open | {NAMES[r['symbol']]} | {_pct(r['ann_return'])} | "
                    f"{_pct(g['ann_return'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                    f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    return ("\n".join(rows) + "\n\nFit years: July 2016 to December 2020, each expiry day's profit in index points "
            "over the future's open, summed by month. A setting qualifies with a Newey-West t of at least 2 and more "
            "than half its years up. Nothing qualified, so nothing was tested; the bar would have been p below "
            f"{ALPHA114:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT114 / "report.md").write_text(f"# Round 114 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round114 -->\n{b}\n<!-- end:round114 -->"
    readme.write_text(re.sub(r"<!-- begin:round114 -->.*?<!-- end:round114 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
