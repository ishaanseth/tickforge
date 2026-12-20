"""Tables for round 120 (docs/round120_plan.md): python scripts/round3/r120report.py"""

from __future__ import annotations

import json
import re

from futbook import _num, _pct
from r3common import ROOT
from r120 import ALPHA120, N_TESTS120, OUT120

NAMES = {"promoter_buying": "207. Promoter buying", "buyback": "208. Buyback",
         "promoter_selling": "209. Promoter selling or pledging"}  # fmt: skip


def body() -> str:
    dc = json.loads((OUT120 / "data_check.json").read_text())
    rows = ["| Idea | Window | Median shares flagged | Fit periods with 3 or more | Enough? |",
            "|---|---:|---:|---:|:---:|"]  # fmt: skip
    for idea, name in NAMES.items():
        for w in (30, 60):
            v = dc[idea][f"W{w}"]
            rows.append(f"| {name} | {w} days | {v['median_names']:.1f} | {v['share_with_3'] * 100:.0f}% | "
                        f"{'yes' if v['ok'] else 'no'} |")  # fmt: skip
    fit = json.loads((OUT120 / "fit.json").read_text())["grid"]
    gross = {(g["idea"], g["days"]): g for g in json.loads((OUT120 / "gross.json").read_text())}
    frows = ["| Idea | Window | Beyond the market a year | Before costs | Newey-West t | Years up | Skipped | "
             "Qualifies? |", "|---|---:|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for r in fit:
        g = gross[(r["idea"], r["days"])]
        frows.append(f"| {NAMES[r['idea']]} | {r['days']} days | {_pct(r['ann_return'])} | "
                     f"{_pct(g['ann_return_before_costs'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                     f"{r['skipped']} | {'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    t = json.loads((OUT120 / "test.json").read_text())["promoter_selling"]
    trow = ["| Test, January 2021 to November 2026 | Beyond the market a year | Newey-West t | One-sided p | "
            "Years up |",
            "|---|---:|---:|---:|---:|",
            f"| **209, 60 days (frozen)** | **{_pct(t['ann_return'])}** | **{_num(t['t_nw'])}** | "
            f"**{t['p_one_sided']:.4f}** | **{t['years_up']} of {t['years']}** |"]  # fmt: skip
    return ("\n".join(rows) + "\n\nData check on the 54 fit periods (expiries July 2016 to December 2020). Promoter "
            "buying had too few shares, so it was not fitted.\n\n" + "\n".join(frows) + "\n\nFit years, net of "
            "costs, judged beyond the market with the fit-year beta to the Nifty future. A setting qualifies with a "
            "Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.\n\n"
            + "\n".join(trow) + f"\n\nThe bar is p below 0.05 / {N_TESTS120} = {ALPHA120:.6f}; the rule "
            f"{'passes' if t['passes'] else 'fails'}. Worst test month: {_pct(t['worst_month'])}.")  # fmt: skip


if __name__ == "__main__":
    b = body()
    (OUT120 / "report.md").write_text(f"# Round 120 results\n\n{b}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round120 -->\n{b}\n<!-- end:round120 -->"
    readme.write_text(re.sub(r"<!-- begin:round120 -->.*?<!-- end:round120 -->", lambda _: block, text,
                             flags=re.DOTALL))  # fmt: skip
    print(b)
