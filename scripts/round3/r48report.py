"""Tables for round 48 (docs/round48_plan.md).

    python scripts/round3/r48report.py

Reads results/round48/pairs_fit.json, gross.json, data_check.json, pairs_test.json and test_gross.json; writes
results/round48/report.md and refreshes the tables between the `<!-- begin:round48 -->` and `<!-- end:round48 -->`
markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

from r3common import ROOT
from r48 import ALPHA48, N_TESTS48, OUT48

README = ROOT / "README.md"


def read(name: str) -> Any:
    p = OUT48 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def main() -> None:
    check = read("data_check.json")
    gross = {g["n"]: g["ann_return_before_costs"] for g in read("gross.json")}
    rows = [
        "| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Pair trades | Qualifies? |",
        "|---|---|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in read("pairs_fit.json")["grid"]:
        rows.append(
            f"| 112. Pairs trading | n = {r['n']} pairs | {pct(r['ann_return'])} | {pct(gross[r['n']])} | "
            f"{num(r['t_nw'])} | {r['years_up']} of {r['years']} | {r['trades']} | "
            f"{'yes' if r['qualifies'] else 'no'} |"
        )
    fit_note = (
        "Fit months November 2016 to December 2020. Each month end, the n pairs of shares with a stock future whose "
        "scaled total return indices stayed closest over 250 trading days are formed; for 126 trading days a pair "
        "opens the day after its gap passes 2 standard deviations and closes the day after the two cross. Six "
        "monthly portfolios run at once. Returns are the shares', costs round 10's stock futures costs with a roll "
        f"at each expiry. The data check found a median of {check['median_shares']:.0f} eligible shares at each "
        "formation. A setting qualifies with a Newey-West t of at least 2 and more than half its years up; the "
        "qualifying setting with the best Sharpe ratio was frozen."
    )
    body = "\n".join(rows) + "\n\n" + fit_note
    t = read("pairs_test.json")
    if t is not None:
        tg = read("test_gross.json")
        c = t["checks"]
        test_rows = [
            "| Frozen rule | Period | Beyond Nifty a year | Sharpe | One-sided p | Years up | Passes? |",
            "|---|---|---:|---:|---:|---:|:---:|",
            f"| n = {t['rule']['n']} pairs | 2021 to 16 Dec 2026 | {pct(t['ann_return'])} | {num(t['sharpe'])} | "
            f"{t['p_one_sided']:.3f} | {t['years_up']} of {t['years']} | {'yes' if t['passes'] else 'no'} |",
            f"| twice the costs | 2021 to 2026 | {pct(c['double_costs']['ann_return'])} | "
            f"{num(c['double_costs']['sharpe'])} | {c['double_costs']['p_one_sided']:.3f} | "
            f"{c['double_costs']['years_up']} of {c['double_costs']['years']} | |",
            f"| | 2021 to 2023 | {pct(c['2021_2023']['ann_return'])} | {num(c['2021_2023']['sharpe'])} | "
            f"{c['2021_2023']['p_one_sided']:.3f} | {c['2021_2023']['years_up']} of {c['2021_2023']['years']} | |",
            f"| | 2024 on | {pct(c['2024_on']['ann_return'])} | {num(c['2024_on']['sharpe'])} | "
            f"{c['2024_on']['p_one_sided']:.3f} | {c['2024_on']['years_up']} of {c['2024_on']['years']} | |",
        ]
        body += (
            "\n\n" + "\n".join(test_rows) + "\n\n"
            f"Run once on the test years with the fit's beta. The bar was p below 0.05 / {N_TESTS48} = "
            f"{ALPHA48:.6f}. As a description only, the frozen rule made {pct(tg['ann_return_before_costs'])} a year "
            f"before costs on the test years ({tg['trades']} pair trades), against "
            f"{pct(gross[t['rule']['n']])} on the fit years."
        )
    (OUT48 / "report.md").write_text("# Round 48 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round48 -->.*?<!-- end:round48 -->",
        lambda _: f"<!-- begin:round48 -->\n{body}\n<!-- end:round48 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
