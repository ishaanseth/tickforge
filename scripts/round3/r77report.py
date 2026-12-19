"""Tables for round 77 (docs/round77_plan.md): python scripts/round3/r77report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r77 import ALPHA77, GRIDS, N_TESTS77, OUT77

LABEL = {"pcr": "151. Put-call ratio", "buildup": "152. Open-interest build-up", "rollover": "153. Rollover"}


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%".replace("-", "−")


def _t(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def _setting(idea: str, row: dict[str, object]) -> str:
    if idea == "pcr":
        return f"median of {row['lookback']} days, held {row['hold']} day{'s' if row['hold'] != 1 else ''}"
    if idea == "buildup":
        th = float(str(row["threshold"])) * 100
        return f"change over {th:.0f}%, held {row['hold']} day{'s' if row['hold'] != 1 else ''}"
    return f"read {row['days_before']} day{'s' if row['days_before'] != 1 else ''} before expiry"


def report() -> str:
    fit = json.loads((OUT77 / "fit.json").read_text())
    gross = json.loads((OUT77 / "gross.json").read_text())
    rows = ["| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |",
            "|---|---|---:|---:|---:|---:|:---:|"]  # fmt: skip
    for idea in GRIDS:
        for r, g in zip(fit[idea], gross[idea], strict=True):
            rows.append(f"| {LABEL[idea]} | {_setting(idea, r)} | {_pct(r['ann_return'])} | "
                        f"{_pct(g['ann_return_before_costs'])} | {_t(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                        f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    body = "\n".join(rows) + (
        "\n\nFit years: February 2010 (March 2011 for the rollover) to December 2020, Nifty and Bank Nifty near "
        "futures averaged, beyond each index's own buy-and-hold future with beta fitted on these years, readings from "
        "day t's file traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at "
        "least 2, more than half its years up and at most 10% of months skipped."
    )
    tpath = OUT77 / "test.json"
    tested = {} if not tpath.exists() else {k: v for k, v in json.loads(tpath.read_text()).items() if v}
    if tested:
        body += "\n\n| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | " \
            "Bootstrap p | Years up | Passes? |\n|---|---:|---:|---:|---:|---:|:---:|"  # fmt: skip
        for idea, t in tested.items():
            body += (f"\n| {LABEL[idea]} | {_pct(t['ann_return'])} | {_t(t['sharpe'])} | {t['p_one_sided']:.4f} | "
                     f"{t['p_bootstrap']:.4f} | {t['years_up']} of {t['years']} | "
                     f"{'yes' if t['passes'] else 'no'} |")  # fmt: skip
        body += f"\n\nThe bar is p below 0.05 / {N_TESTS77} = {ALPHA77:.6f} by both Newey-West and the bootstrap."
    else:
        body += f" Nothing qualified, so nothing was tested; the bar would have been p below {ALPHA77:.6f}."
    (OUT77 / "report.md").write_text(f"# Round 77 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round77 -->\n{body}\n<!-- end:round77 -->"
    new = re.sub(r"<!-- begin:round77 -->.*?<!-- end:round77 -->", lambda _: block, text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)
    return body


if __name__ == "__main__":
    print(report())
