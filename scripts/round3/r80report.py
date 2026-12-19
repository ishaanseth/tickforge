"""Tables for round 80 (docs/round80_plan.md): python scripts/round3/r80report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r80 import ALPHA80, GRID80, N_TESTS80, OUT80

LABEL = {"client_follow": "159. Following clients"}


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%".replace("-", "−")


def _t(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def _setting(idea: str, row: dict[str, object]) -> str:
    if idea == "fii_change":
        return f"change over {row['k']} day{'s' if row['k'] != 1 else ''}"
    return f"median of {row['lookback']} days, held {row['hold']} day{'s' if row['hold'] != 1 else ''}"


def report() -> str:
    fit = json.loads((OUT80 / "fit.json").read_text())
    gross = json.loads((OUT80 / "gross.json").read_text())
    rows = ["| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
            "|---|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for idea in {"client_follow": GRID80}:
        for r, g in zip(fit[idea], gross[idea], strict=True):
            rows.append(f"| {LABEL[idea]} | {_setting(idea, r)} | {_pct(r['ann_return'])} | "
                        f"{_pct(g['ann_return_before_costs'])} | {_t(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                        f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    body = "\n".join(rows) + (
        "\n\nFit years: April 2012 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta "
        "fitted on these years, readings from day t's participant file traded at day t+1's close (docs/METHOD.md rule "
        "1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of "
        "months skipped. Chosen from round 79's fit years, so this fit is only a formality."
    )
    tpath = OUT80 / "test.json"
    tested = {} if not tpath.exists() else {k: v for k, v in json.loads(tpath.read_text()).items() if v}
    if tested:
        body += "\n\n| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | " \
            "Bootstrap p | Years up | Passes? |\n|---|---:|---:|---:|---:|---:|:---:|"  # fmt: skip
        for idea, t in tested.items():
            body += (f"\n| {LABEL[idea]} | {_pct(t['ann_return'])} | {_t(t['sharpe'])} | {t['p_one_sided']:.4f} | "
                     f"{t['p_bootstrap']:.4f} | {t['years_up']} of {t['years']} | "
                     f"{'yes' if t['passes'] else 'no'} |")  # fmt: skip
        body += f"\n\nThe bar is p below 0.05 / {N_TESTS80} = {ALPHA80:.6f} by both Newey-West and the bootstrap."
    else:
        body += f" Nothing qualified, so nothing was tested; the bar would have been p below {ALPHA80:.6f}."
    (OUT80 / "report.md").write_text(f"# Round 80 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round80 -->\n{body}\n<!-- end:round80 -->"
    new = re.sub(r"<!-- begin:round80 -->.*?<!-- end:round80 -->", lambda _: block, text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)
    return body


if __name__ == "__main__":
    print(report())
