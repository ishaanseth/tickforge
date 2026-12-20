"""Tables for round 138 (docs/round138_plan.md): python scripts/round3/r138report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r138 import N_TESTS138, OUT138


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


if __name__ == "__main__":
    fit = json.loads((OUT138 / "fit.json").read_text())["grid"]
    gross = json.loads((OUT138 / "gross.json").read_text())
    rows = ["| Low readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |",
            "|---|---:|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for f, g in zip(fit, gross, strict=True):
        t = f"{f['t_nw']:.2f}".replace("-", "−")
        ok = "yes" if f["qualifies"] else "no"
        rows.append(f"| {f['low']} | {pct(f['ann_return'])} | {pct(g['ann_return'])} | {t} | {f['years_up']} of "
                    f"{f['years']} | {f['beta']:.2f} | {ok} |")  # fmt: skip
    body = ("\n".join(rows) + "\n\nFit years January 2010 to December 2020: long Nifty futures while the month's "
            "cross-sectional tail risk is above the median of earlier months, flat or short otherwise, read at a "
            "month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would "
            f"have been p below {0.05 / N_TESTS138:.6f}.")  # fmt: skip
    (OUT138 / "report.md").write_text(f"# Round 138 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round138 -->.*?<!-- end:round138 -->",
                             lambda _: f"<!-- begin:round138 -->\n{body}\n<!-- end:round138 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
