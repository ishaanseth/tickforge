"""Tables for round 184 (docs/round184_plan.md): python scripts/round3/r184report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r184 import OUT184


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT184 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT184 / "gross.json").read_text())
    rows = ["| Shares bought | Beyond the market a year | Before costs | Average April | Newey-West t | Years up | "
            "Qualifies? |", "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        aprils = [v for m, v in f["monthly"] if m % 100 == 4]
        rows.append(f"| {f['n']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | "
                    f"{pct(sum(aprils) / len(aprils))} | {num(f['t_nw'])} | {f['years_up']} of {f['years']} | "
                    f"{ok} |")  # fmt: skip
    note = "" if any(f["qualifies"] for f in fit) else " No setting qualified, so the test years were not run."
    body = ("\n".join(rows) + "\n\nFit years 2010 to 2020: at the close of March's last trading day, the N shares "
            "among the 200 most traded that fell most over the tax year, bought at the next close against a Nifty "
            "futures short and sold at April's last close, flat in other months, beyond the market with the "
            "fit-year beta." + note)  # fmt: skip
    (OUT184 / "report.md").write_text(f"# Round 184 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round184 -->.*?<!-- end:round184 -->",
                             lambda _: f"<!-- begin:round184 -->\n{body}\n<!-- end:round184 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
