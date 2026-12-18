"""Tables for round 62 (docs/round62_plan.md).

    python scripts/round3/r62report.py

Reads results/round62/fit.json, test.json and diagnostics.json; writes results/round62/report.md and refreshes the
tables between the `<!-- begin:round62 -->` and `<!-- end:round62 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from typing import Any

from r3common import ROOT
from r62 import ALPHA62, N_TESTS62, OUT62

README = ROOT / "README.md"
NAMES = {
    "dearest_options": "A. Selling the dearest stock straddles (round 12)",
    "away_from_max_pain": "B. Away from max pain, last day (round 59)",
    "month_winners": "C. The month's winners, last day (round 61)",
    "etf_switching": "D. Switching among Indian ETFs and gold (round 56)",
}


def read(name: str) -> Any:
    return json.loads((OUT62 / name).read_text())


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def pval(x: float) -> str:
    return f"{x:.4f}" if x >= 0.0001 else f"{x:.1e}"


def main() -> None:
    fit, test, diag = read("fit.json"), read("test.json"), read("diagnostics.json")
    w = test["weights"]
    rows = [
        "| Part | Weight | Fit: return a year | Fit: Sharpe | Test: return a year | Test: Sharpe | Test: years up |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for k, name in NAMES.items():
        f, t = fit["parts"][k], test["checks"]["parts"][k]
        rows.append(
            f"| {name} | {num(w[k])} | {pct(f['ann_return'])} | {num(f['sharpe'])} | {pct(t['ann_return'])} | "
            f"{num(t['sharpe'])} | {t['years_up']} of {t['years']} |"
        )
    fit_sharpe = fit["ann_return"] / fit["ann_vol"]
    rows.append(
        f"| **The book** | 1.00 | **{pct(fit['ann_return'])}** | **{num(fit_sharpe)}** | "
        f"**{pct(test['ann_return'])}** | **{num(test['sharpe'])}** | **{test['years_up']} of {test['years']}** |"
    )
    years: dict[int, float] = defaultdict(lambda: 1.0)
    for month, r in test["monthly"]:
        years[month // 100] *= 1 + r
    yrow = "| " + " | ".join(str(y) for y in sorted(years)) + " |"
    yline = "|" + "---:|" * len(years)
    yvals = "| " + " | ".join(pct(v - 1) for _, v in sorted(years.items())) + " |"
    c = test["checks"]
    lag = diag["signal_a_day_earlier"]["book"]
    checks = [
        "| Check | Return a year | Sharpe | One-sided p | Years up |",
        "|---|---:|---:|---:|---:|",
        f"| **The test, as frozen** | **{pct(test['ann_return'])}** | **{num(test['sharpe'])}** | "
        f"**{pval(test['p_one_sided'])}** | **{test['years_up']} of {test['years']}** |",
        f"| 2021 to 2023 only | {pct(c['2021_2023']['ann_return'])} | {num(c['2021_2023']['sharpe'])} | "
        f"{pval(c['2021_2023']['p_one_sided'])} | {c['2021_2023']['years_up']} of 3 |",
        f"| 2024 on only | {pct(c['2024_on']['ann_return'])} | {num(c['2024_on']['sharpe'])} | "
        f"{pval(c['2024_on']['p_one_sided'])} | {c['2024_on']['years_up']} of 3 |",
    ]
    for label, d in (
        ("Costs 1.25 times", diag["costs_x1.25"]),
        ("Costs 1.5 times", diag["costs_x1.5"]),
        ("Costs twice", c["double_costs"]),
        ("B and C ranked a day earlier", lag),
    ):
        checks.append(
            f"| {label} | {pct(d['ann_return'])} | {num(d['sharpe'])} | {pval(d['p_one_sided'])} | "
            f"{d['years_up']} of {d['years']} |"
        )
    note = (
        f"Weights are each part's inverse volatility on the fit years (July 2016 to December 2020), frozen in "
        f"`results/round62/frozen.json` before the test ran. The test is January 2021 to November 2026, "
        f"{test['months']} months, after each part's own costs. It passes with a positive mean, more than half its "
        f"years up and a one-sided Newey-West p (6 lags) below 0.05 / {N_TESTS62} = {ALPHA62:.6f}. The book's worst "
        f"month lost {pct(-test['worst_month'])} and its deepest fall was {pct(-test['max_drawdown'])}. Returns are "
        "per rupee of notional; margin is not modelled. Every row but the first is a description run after the "
        f"test; B and C's returns were {num(c['correlations']['away_from_max_pain~month_winners'])} correlated on "
        f"the test months ({num(fit['correlations']['away_from_max_pain~month_winners'])} on the fit years)."
    )
    body = (
        "\n".join(rows)
        + "\n\nThe book by calendar year, after costs:\n\n"
        + "\n".join([yrow, yline, yvals])
        + "\n\n"
        + "\n".join(checks)
        + "\n\n"
        + note
    )
    (OUT62 / "report.md").write_text("# Round 62 results\n\n" + body + "\n")
    print(body)
    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round62 -->.*?<!-- end:round62 -->",
        lambda _: f"<!-- begin:round62 -->\n{body}\n<!-- end:round62 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
