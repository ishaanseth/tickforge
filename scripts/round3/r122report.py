"""Tables for round 122 (docs/round122_plan.md): python scripts/round3/r122report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r122 import ALPHA122, OUT122

NAMES = {"fii_options": "211. FIIs' option side", "client_contra": "212. Clients' option side, read the other way"}


def body() -> str:
    fit = json.loads((OUT122 / "fit.json").read_text())
    gross = json.loads((OUT122 / "gross.json").read_text())
    rows = ["| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
            "|---|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for idea, grid in fit.items():
        for r, g in zip(grid, gross[idea], strict=True):
            held = "held 1 day" if r["hold"] == 1 else "read every 5 days"
            rows.append(f"| {NAMES[idea]} | median of {r['lookback']} days, {held} | {_pct(r['ann_return'])} | "
                        f"{_pct(g['ann_return_before_costs'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} "
                        f"| {'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    return ("\n".join(rows) + "\n\nFit years: October 2016 to December 2020, the Nifty near future, beyond its "
            "buy-and-hold future with beta fitted on these years, readings from day t's participant file traded at "
            "day t+1's close. A setting qualifies with a Newey-West t of at least 2, more than half its years up and "
            f"at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below "
            f"{ALPHA122:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT122 / "report.md").write_text(f"# Round 122 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round122 -->\n{b}\n<!-- end:round122 -->"
    readme.write_text(re.sub(r"<!-- begin:round122 -->.*?<!-- end:round122 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
