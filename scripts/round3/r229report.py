"""Tables for round 229 (docs/round229_plan.md): python scripts/round3/r229report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r229 import ALPHA229, OUT229


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT229 / "fit.json").read_text())
    gross = json.loads((OUT229 / "gross.json").read_text())
    t = json.loads((OUT229 / "test.json").read_text())
    w = fit["weights"]
    body = (
        "| Years | Beyond the markets a year | Newey-West t | p (bootstrap) | Years up |\n"
        "|---|---:|---:|---:|---:|\n"
        f"| Fit, 2009-01 to 2020-12 | {pct(fit['ann_return'])} (before costs {pct(gross['ann_return_before_costs'])}) "
        f"| {fit['t_nw']:.2f} | | {fit['years_up']} of {fit['years']} |\n"
        f"| Test, 2021-01 to 2026-11 | {pct(t['ann_return'])} (1.5 times costs {pct(t['costs_x1.5']['ann_return'])}) "
        f"| {t['t_nw']:.2f} | {t['p_bootstrap']:.3f} | {t['years_up']} of {t['years']} |\n\n"
        f"Weights from fit-year volatility: round 213's Nifty timing {100 * w['r213']:.0f}%, round 219's Nifty skew "
        f"trade {100 * w['r219']:.0f}%, round 224's Bank Nifty skew trade {100 * w['r224']:.0f}%, each beyond its own "
        f"market with its own fit beta. On the test years the book earned {pct(t['ann_return'])} a year with p "
        f"{t['p_one_sided']:.2f}, far from the bar of {ALPHA229:.6f}. It fails."
    )
    (OUT229 / "report.md").write_text(f"# Round 229 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round229 -->.*?<!-- end:round229 -->",
                             lambda _: f"<!-- begin:round229 -->\n{body}\n<!-- end:round229 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
