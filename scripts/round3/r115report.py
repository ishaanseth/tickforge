"""Tables for round 115 (docs/round115_plan.md): python scripts/round3/r115report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r115 import ALPHA115, OUT115


def body() -> str:
    fit = json.loads((OUT115 / "fit.json").read_text())["grid"][0]
    gross = json.loads((OUT115 / "gross.json").read_text())["grid"][0]
    first = json.loads((OUT115 / "fit_first_run_future_settlement.json").read_text())["grid"][0]
    rows = [
        "| Idea | Run | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|:---:|",
        f"| 202. Expiry-day straddles, both indexes | settled at the index close | {_pct(fit['ann_return'])} | "
        f"{_pct(gross['ann_return'])} | {_num(fit['t_nw'])} | {fit['years_up']} of {fit['years']} | "
        f"{'yes' if fit['qualifies'] else 'no'} |",
        f"| 202. Expiry-day straddles, both indexes | first run, settled at a future's close (wrong) | "
        f"{_pct(first['ann_return'])} | | {_num(first['t_nw'])} | {first['years_up']} of {first['years']} | (yes) |",
    ]
    return ("\n".join(rows) + "\n\nFit years: July 2016 to December 2020, the mean of the two indexes' monthly "
            "returns. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. Settled "
            "correctly, nothing qualified, so nothing counts as tested; the bar would have been p below "
            f"{ALPHA115:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT115 / "report.md").write_text(f"# Round 115 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round115 -->\n{b}\n<!-- end:round115 -->"
    readme.write_text(re.sub(r"<!-- begin:round115 -->.*?<!-- end:round115 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
