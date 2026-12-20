"""Tables for round 123 (docs/round123_plan.md): python scripts/round3/r123report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r123 import ALPHA123, OUT123


def body() -> str:
    fit = json.loads((OUT123 / "fit.json").read_text())["grid"]
    gross = {g["k"]: g for g in json.loads((OUT123 / "gross.json").read_text())}
    rows = ["| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
            "|---|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for r in fit:
        g = gross[r["k"]]
        rows.append(f"| 213. Straddles whose buyers kept losing | K = {r['k']} | {_pct(r['ann_return'])} | "
                    f"{_pct(g['ann_return_before_costs'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                    f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    return ("\n".join(rows) + "\n\nFit periods only (expiries July 2017 to December 2020), one return per monthly "
            "expiry, per rupee of notional, net of round 12's costs, beyond the market with the fit-year beta. A "
            "setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its "
            f"periods skipped. Nothing qualified, so nothing was tested; the bar would have been p below "
            f"{ALPHA123:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT123 / "report.md").write_text(f"# Round 123 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round123 -->\n{b}\n<!-- end:round123 -->"
    readme.write_text(re.sub(r"<!-- begin:round123 -->.*?<!-- end:round123 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
