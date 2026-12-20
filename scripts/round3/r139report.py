"""Tables for round 139 (docs/round139_plan.md): python scripts/round3/r139report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r139 import ALPHA139, OUT139


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT139 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT139 / "gross.json").read_text())
    rows = ["| High readings | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
            "|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['high']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {f['t_nw']:.2f} | "
                    f"{f['years_up']} of {f['years']} | {ok} |")  # fmt: skip
    t = json.loads((OUT139 / "test.json").read_text())
    h = t["halves"]
    body = (
        "\n".join(rows)
        + "\n\nFit years January 2010 to December 2020 (the mirror of round 138, so qualifying there means little).\n\n"
        "| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |\n"
        "|---|---:|---:|---:|---:|\n"
        f"| **The frozen rule ({t['rule']['high']} after high readings)** | **{pct(t['ann_return'])}** | "
        f"**{t['sharpe']:.2f}** | **{t['p_one_sided']:.4f}** | **{t['years_up']} of {t['years']}** |\n"
        f"| Twice the costs | {pct(t['double_costs']['ann_return'])} | {t['double_costs']['sharpe']:.2f} | "
        f"{t['double_costs']['p_one_sided']:.4f} | {t['double_costs']['years_up']} of {t['double_costs']['years']} |\n"
        f"| 2021 to 2023 | {pct(h['2021_2023']['ann_return'])} | {h['2021_2023']['sharpe']:.2f} | "
        f"{h['2021_2023']['p_one_sided']:.4f} | {h['2021_2023']['years_up']} of {h['2021_2023']['years']} |\n"
        f"| 2024 on | {pct(h['2024_on']['ann_return'])} | {h['2024_on']['sharpe']:.2f} | "
        f"{h['2024_on']['p_one_sided']:.4f} | {h['2024_on']['years_up']} of {h['2024_on']['years']} |\n\n"
        f"The bar is p below 0.05 / 229 = {ALPHA139:.6f} by both Newey-West and a block bootstrap (p "
        f"{t['p_bootstrap']:.4f}), more than half the years up, and a positive mean at 1.5 times the costs; the rule "
        "fails."
    )
    (OUT139 / "report.md").write_text(f"# Round 139 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round139 -->.*?<!-- end:round139 -->",
                             lambda _: f"<!-- begin:round139 -->\n{body}\n<!-- end:round139 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
