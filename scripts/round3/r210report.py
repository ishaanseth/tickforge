"""Tables for round 210 (docs/round210_plan.md): python scripts/round3/r210report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r210 import ALPHA210, OUT210


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT210 / "fit.json").read_text())["grid"][0]
    gross = json.loads((OUT210 / "gross.json").read_text())[0]
    t = json.loads((OUT210 / "test.json").read_text())
    beta = f"{fit['beta']:.2f}".replace("-", "−")
    body = (
        "| Years | Beyond the market a year | Newey-West t | p (bootstrap) | Years up |\n"
        "|---|---:|---:|---:|---:|\n"
        f"| Fit, 2016-07 to 2020-12 | {pct(fit['ann_return'])} (before costs {pct(gross['ann_return_before_costs'])}) "
        f"| {fit['t_nw']:.2f} | | {fit['years_up']} of {fit['years']} |\n"
        f"| Test, 2021-01 to 2026-11 | {pct(t['ann_return'])} (1.5 times costs {pct(t['costs_x1.5']['ann_return'])}) "
        f"| {t['t_nw']:.2f} | {t['p_bootstrap']:.3f} | {t['years_up']} of {t['years']} |\n\n"
        "The 60-day window qualified on the fit years (the 30-day window failed the data check) and was frozen with "
        f"its beta of {beta}. On the test years it earned {pct(t['ann_return'])} a year beyond the market with p "
        f"{t['p_one_sided']:.2f}, far from the bar of {ALPHA210:.6f}. It fails."
    )
    (OUT210 / "report.md").write_text(f"# Round 210 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round210 -->.*?<!-- end:round210 -->",
                             lambda _: f"<!-- begin:round210 -->\n{body}\n<!-- end:round210 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
