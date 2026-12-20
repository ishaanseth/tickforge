"""Tables for round 119 (docs/round119_plan.md): python scripts/round3/r119report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r119 import ALPHA119, N_TESTS119, OUT119

NAMES = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}


def body() -> str:
    fit = json.loads((OUT119 / "fit.json").read_text())["grid"]
    gross = {(g["symbol"], g["w"]): g for g in json.loads((OUT119 / "gross.json").read_text())["grid"]}
    rows = [
        "| Idea | Index | Width | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in fit:
        g = gross[(r["symbol"], r["w"])]
        ok = "yes" if r["qualifies"] else "no"
        name, up = NAMES[r["symbol"]], f"{r['years_up']} of {r['years']}"
        rows.append(f"| 206. Strangles, last three days | {name} | {r['w']:.0%} | {_pct(r['ann_return'])} | "
                    f"{_pct(g['ann_return'])} | {_num(r['t_nw'])} | {up} | {ok} |")  # fmt: skip
    t = json.loads((OUT119 / "test.json").read_text())
    tw = t["twice_costs"]
    trows = [
        "| Test, January 2021 to November 2026 | After costs a year | Newey-West t | One-sided p | Years up |",
        "|---|---:|---:|---:|---:|",
        f"| **Bank Nifty, 2% (frozen)** | **{_pct(t['ann_return'])}** | **{_num(t['t_nw'])}** | "
        f"**{t['p_one_sided']:.4f}** | **{t['years_up']} of {t['years']}** |",
        f"| Twice the costs | {_pct(tw['ann_return'])} | {_num(tw['t_nw'])} | {tw['p_one_sided']:.4f} | |",
        f"| 2021 to 2023 | {_pct(t['2021_2023'])} | | | |",
        f"| 2024 on | {_pct(t['2024_on'])} | | | |",
    ]
    verdict = "passes" if t["passes"] else "fails"
    return ("\n".join(rows) + "\n\nFit years: July 2016 to December 2020, each trade's profit in index points over the "
            "future's close at entry, summed by the month of expiry. A setting qualifies with a Newey-West t of at "
            "least 2 and more than half its years up.\n\n" + "\n".join(trows) + f"\n\nThe bar is p below 0.05 / "
            f"{N_TESTS119} = {ALPHA119:.6f}; the rule {verdict}. Worst test month: "
            f"{_pct(t['worst_month'])}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT119 / "report.md").write_text(f"# Round 119 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round119 -->\n{b}\n<!-- end:round119 -->"
    readme.write_text(re.sub(r"<!-- begin:round119 -->.*?<!-- end:round119 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
