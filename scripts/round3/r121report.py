"""Tables for round 121 (docs/round121_plan.md): python scripts/round3/r121report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r121 import ALPHA121, OUT121


def body() -> str:
    dc = json.loads((OUT121 / "data_check.json").read_text())
    rows = ["| Hold | Median shares held | Fit periods with 3 or more | Enough? |", "|---:|---:|---:|:---:|"]
    for h in (1, 3, 6):
        v = dc[f"H{h}"]
        rows.append(f"| {h} periods | {v['median_names']:.1f} | {v['share_with_3'] * 100:.0f}% | "
                    f"{'yes' if v['ok'] else 'no'} |")  # fmt: skip
    fit = json.loads((OUT121 / "fit.json").read_text())["grid"]
    gross = {g["hold"]: g for g in json.loads((OUT121 / "gross.json").read_text())}
    frows = ["| Hold | Beyond the market a year | Before costs | Newey-West t | Years up | Skipped | Qualifies? |",
             "|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for r in fit:
        ok = "yes" if r["qualifies"] else "no"
        frows.append(f"| {r['hold']} periods | {_pct(r['ann_return'])} | "
                     f"{_pct(gross[r['hold']]['ann_return_before_costs'])} | {_num(r['t_nw'])} | "
                     f"{r['years_up']} of {r['years']} | {r['skipped']} | {ok} |")  # fmt: skip
    return ("\n".join(rows) + f"\n\nData check on the 54 fit periods (expiries July 2016 to December 2020), "
            f"{dc['events_fit']} falls of 20% or more in all.\n\n" + "\n".join(frows) + "\n\nFit years, net of costs, "
            "judged beyond the market with the fit-year beta to the Nifty future. Nothing qualified, so nothing was "
            f"tested; the bar would have been p below {ALPHA121:.6f}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT121 / "report.md").write_text(f"# Round 121 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round121 -->\n{b}\n<!-- end:round121 -->"
    readme.write_text(re.sub(r"<!-- begin:round121 -->.*?<!-- end:round121 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
