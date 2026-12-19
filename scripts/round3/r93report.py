"""Tables for round 93 (docs/round93_plan.md): python scripts/round3/r93report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r93 import ALPHA93, GRID93, N_TESTS93, OUT93

LABEL = {"flows": "177. Following foreign flows"}


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%".replace("-", "−")


def _t(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def _setting(idea: str, row: dict[str, object]) -> str:
    return {"above_zero": "long after net buying", "above_median": "long above the 12-month median"}[str(row["high"])]


def report() -> str:
    fit = json.loads((OUT93 / "fit.json").read_text())
    gross = json.loads((OUT93 / "gross.json").read_text())
    rows = ["| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
            "|---|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for idea in {"flows": GRID93}:
        for r, g in zip(fit[idea], gross[idea], strict=True):
            rows.append(f"| {LABEL[idea]} | {_setting(idea, r)} | {_pct(r['ann_return'])} | "
                        f"{_pct(g['ann_return_before_costs'])} | {_t(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                        f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    body = "\n".join(rows) + (
        "\n\nFit years: February 2010 to December 2020, the Nifty near future, beyond its buy-and-hold future with "
        "beta fitted on these years, each month's flow read on the third F&O day of the next month and traded at the "
        "next close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half "
        "its years up and at most 10% of months skipped."
    )
    tpath = OUT93 / "test.json"
    tested = {} if not tpath.exists() else {k: v for k, v in json.loads(tpath.read_text()).items() if v}
    if tested:
        body += "\n\n| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | " \
            "Bootstrap p | Years up | Passes? |\n|---|---:|---:|---:|---:|---:|:---:|"  # fmt: skip
        for idea, t in tested.items():
            body += (f"\n| {LABEL[idea]} | {_pct(t['ann_return'])} | {_t(t['sharpe'])} | {t['p_one_sided']:.4f} | "
                     f"{t['p_bootstrap']:.4f} | {t['years_up']} of {t['years']} | "
                     f"{'yes' if t['passes'] else 'no'} |")  # fmt: skip
        body += f"\n\nThe bar is p below 0.05 / {N_TESTS93} = {ALPHA93:.6f} by both Newey-West and the bootstrap."
    else:
        body += f" Nothing qualified, so nothing was tested; the bar would have been p below {ALPHA93:.6f}."
    (OUT93 / "report.md").write_text(f"# Round 93 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round93 -->\n{body}\n<!-- end:round93 -->"
    new = re.sub(r"<!-- begin:round93 -->.*?<!-- end:round93 -->", lambda _: block, text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)
    return body


if __name__ == "__main__":
    print(report())
