"""Tables for round 127 (docs/round127_plan.md): python scripts/round3/r127report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r127 import ALPHA127, OUT127


def body() -> str:
    dc = json.loads((OUT127 / "data_check.json").read_text())
    fit = json.loads((OUT127 / "fit.json").read_text())["grid"]
    gross = {g["days"]: g for g in json.loads((OUT127 / "gross.json").read_text())}
    rows = ["| Idea | Window | Median shares flagged | Beyond the market a year | Before costs | Newey-West t | "
            "Years up | Qualifies? |", "|---|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for r in fit:
        g = gross[r["days"]]
        rows.append(f"| 217. Order wins | {r['days']} days | {dc['W' + str(r['days'])]['median_names']:.0f} | "
                    f"{_pct(r['ann_return'])} | {_pct(g['ann_return_before_costs'])} | {_num(r['t_nw'])} | "
                    f"{r['years_up']} of {r['years']} | {'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    return ("\n".join(rows) + "\n\nFit years: expiries July 2016 to December 2020, net of costs, beyond the market "
            "with the fit-year beta to the Nifty future. A setting qualifies with a Newey-West t of at least 2, more "
            "than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the "
            f"bar would have been p below {ALPHA127:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT127 / "report.md").write_text(f"# Round 127 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round127 -->\n{b}\n<!-- end:round127 -->"
    readme.write_text(re.sub(r"<!-- begin:round127 -->.*?<!-- end:round127 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
