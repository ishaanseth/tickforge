"""Tables for round 181 (docs/round181_plan.md): python scripts/round3/r181report.py"""

from __future__ import annotations

import json
import re

import numpy as np
from r3common import ROOT, summarise
from r181 import N_TESTS181, OUT181


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT181 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT181 / "gross.json").read_text())
    rows = ["| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['hold']} days | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years April 2013 to December 2020: long Nifty futures while DIIs' net index "
            "futures position, over all index futures longs, is above its median of the previous 250 file days, short "
            "otherwise, read every 5 or 20 file days and traded at the next close, beyond the market with the "
            "fit-year beta.")  # fmt: skip
    t = json.loads((OUT181 / "test.json").read_text())
    ms = np.array([m for m, _ in t["monthly"]])
    x = np.array([v for _, v in t["monthly"]])
    trows = ["| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |",
             "|---|---:|---:|---:|---:|",
             f"| **The frozen rule** | **{pct(t['ann_return'])}** | **{num(t['sharpe'])}** | "
             f"**{t['p_one_sided']:.4f}** | **{t['years_up']} of {t['years']}** |"]  # fmt: skip
    d = t["double_costs"]
    trows.append(f"| Twice the costs | {pct(d['ann_return'])} | {num(d['sharpe'])} | {d['p_one_sided']:.4f} | "
                 f"{d['years_up']} of {d['years']} |")  # fmt: skip
    for lab, k in (("2021 to 2023", ms <= 202312), ("2024 on", ms >= 202401)):
        s = summarise(ms[k], x[k])
        trows.append(f"| {lab} | {pct(s['ann_return'])} | {num(s['sharpe'])} | {s['p_one_sided']:.4f} | "
                     f"{s['years_up']} of {s['years']} |")  # fmt: skip
    verdict = "passes" if t["passes"] else "fails"
    body += ("\n\n" + "\n".join(trows) + f"\n\nThe bar is p below 0.05 / {N_TESTS181} = {0.05 / N_TESTS181:.6f} by "
             f"both Newey-West and a block bootstrap (p {t['p_bootstrap']:.4f}), with a positive mean at 1.5 times the "
             f"costs; the rule {verdict}.")  # fmt: skip
    (OUT181 / "report.md").write_text(f"# Round 181 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round181 -->.*?<!-- end:round181 -->",
                             lambda _: f"<!-- begin:round181 -->\n{body}\n<!-- end:round181 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
