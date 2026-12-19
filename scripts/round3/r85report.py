"""Tables for round 85 (docs/round85_plan.md): python scripts/round3/r85report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r85 import ALPHA85, GRID85, IDEAS, N_TESTS85, OUT85

LABEL = {"skew": "166. Put skew", "term": "167. Inverted term structure"}


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%".replace("-", "−")


def _t(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def _setting(idea: str, row: dict[str, object]) -> str:
    return f"read every {row['hold']} days"


def report() -> str:
    fit = json.loads((OUT85 / "fit.json").read_text())
    gross = json.loads((OUT85 / "gross.json").read_text())
    rows = ["| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
            "|---|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for idea in {i: GRID85 for i in IDEAS}:
        for r, g in zip(fit[idea], gross[idea], strict=True):
            rows.append(f"| {LABEL[idea]} | {_setting(idea, r)} | {_pct(r['ann_return'])} | "
                        f"{_pct(g['ann_return_before_costs'])} | {_t(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                        f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    body = "\n".join(rows) + (
        "\n\nFit years: February 2011 to December 2020, the Nifty near future, beyond its buy-and-hold future with "
        "beta fitted on these years, readings at day t's close traded at day t+1's close (docs/METHOD.md rule 1). "
        "A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months "
        "skipped."
    )
    tpath = OUT85 / "test.json"
    tested = {} if not tpath.exists() else {k: v for k, v in json.loads(tpath.read_text()).items() if v}
    if tested:
        body += "\n\n| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | " \
            "Bootstrap p | Years up | Passes? |\n|---|---:|---:|---:|---:|---:|:---:|"  # fmt: skip
        for idea, t in tested.items():
            body += (f"\n| {LABEL[idea]} | {_pct(t['ann_return'])} | {_t(t['sharpe'])} | {t['p_one_sided']:.4f} | "
                     f"{t['p_bootstrap']:.4f} | {t['years_up']} of {t['years']} | "
                     f"{'yes' if t['passes'] else 'no'} |")  # fmt: skip
        body += f"\n\nThe bar is p below 0.05 / {N_TESTS85} = {ALPHA85:.6f} by both Newey-West and the bootstrap."
    else:
        body += f" Nothing qualified, so nothing was tested; the bar would have been p below {ALPHA85:.6f}."
    (OUT85 / "report.md").write_text(f"# Round 85 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round85 -->\n{body}\n<!-- end:round85 -->"
    new = re.sub(r"<!-- begin:round85 -->.*?<!-- end:round85 -->", lambda _: block, text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)
    return body


if __name__ == "__main__":
    print(report())
