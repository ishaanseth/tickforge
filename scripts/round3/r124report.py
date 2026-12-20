"""Tables for round 124 (docs/round124_plan.md): python scripts/round3/r124report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r124 import ALPHA124, OUT124, trade_cost


def body() -> str:
    fit = json.loads((OUT124 / "fit.json").read_text())["grid"]
    gross = {g["n"]: g for g in json.loads((OUT124 / "gross.json").read_text())}
    rows = ["| Idea | Setting | Beyond the market's carry a year | Before costs | Newey-West t | Years up | "
            "The book itself, after costs | Qualifies? |", "|---|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for r in fit:
        g = gross[r["n"]]
        rows.append(f"| 214. Dearest futures, cash-and-carry | N = {r['n']} | {_pct(r['ann_return'])} | "
                    f"{_pct(g['ann_return_before_costs'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                    f"{_pct(r['book_ann_return'])} | {'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    return ("\n".join(rows) + f"\n\nFit periods only (expiries July 2016 to December 2020), one return per monthly "
            f"expiry per rupee of shares bought, net of costs of {trade_cost() * 100:.2f}% a period, minus the same "
            "trade before costs on every eligible name. A setting qualifies with a Newey-West t of at least 2, more "
            "than half its years up and at most 10% of its periods skipped. Nothing qualified, so nothing was "
            f"tested; the bar would have been p below {ALPHA124:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT124 / "report.md").write_text(f"# Round 124 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round124 -->\n{b}\n<!-- end:round124 -->"
    readme.write_text(re.sub(r"<!-- begin:round124 -->.*?<!-- end:round124 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
