"""Tables for round 211 (docs/round211_plan.md): python scripts/round3/r211report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r211 import ALPHA211, OUT211


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT211 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT211 / "gross.json").read_text())
    t = json.loads((OUT211 / "test.json").read_text())
    rows = ["| Good news | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {num(f['t_nw'])} | "
                    f"{f['years_up']} of {f['years']} | {num(f['beta'])} | "
                    f"{'yes' if f['qualifies'] else 'no'} |")  # fmt: skip
    body = (
        "\n".join(rows)
        + "\n\nFit years July 2017 to December 2020. Both settings qualified; the short one had the higher Sharpe "
        f"and was frozen with its beta of {num(t['beta'])}. On January 2021 to November 2026 it earned "
        f"{pct(t['ann_return'])} a year beyond the market (Sharpe {t['sharpe']:.2f}, p {t['p_one_sided']:.2f}, "
        f"bootstrap p {t['p_bootstrap']:.2f}), up in {t['years_up']} of {t['years']} years, far from the bar of "
        f"{ALPHA211:.6f}. It fails."
    )
    (OUT211 / "report.md").write_text(f"# Round 211 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round211 -->.*?<!-- end:round211 -->",
                             lambda _: f"<!-- begin:round211 -->\n{body}\n<!-- end:round211 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
