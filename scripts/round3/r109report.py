"""Tables for round 109 (docs/round109_plan.md): python scripts/round3/r109report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r109 import ALPHA109, OUT109


def body() -> str:
    fit = json.loads((OUT109 / "fit.json").read_text())["grid"]
    gross = {g["k"]: g for g in json.loads((OUT109 / "gross.json").read_text())["grid"]}
    rows = [
        "| Idea | Shares | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in fit:
        g = gross[r["k"]]
        ok = "yes" if r["qualifies"] else "no"
        rows.append(f"| 196. Stock strangles sold | {r['k']} | {_pct(r['ann_return'])} | {_pct(g['ann_return'])} | "
                    f"{_num(r['t_nw'])} | {r['years_up']} of {r['years']} | {ok} |")  # fmt: skip
    return ("\n".join(rows) + "\n\nFit years: monthly stock expiries July 2016 to December 2020, beyond the market as "
            "round 12 measures it. A setting qualifies with a Newey-West t of at least 2, more than half its years up "
            "and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p "
            f"below {ALPHA109:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT109 / "report.md").write_text(f"# Round 109 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round109 -->\n{b}\n<!-- end:round109 -->"
    readme.write_text(re.sub(r"<!-- begin:round109 -->.*?<!-- end:round109 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
