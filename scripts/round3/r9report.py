"""Tables and a figure for round 9 (docs/round9_plan.md).

    python scripts/round3/r9report.py

Reads results/round9/*_test.json; writes results/round9/report.md and
docs/figures/round9_test.png, and refreshes the table between the `<!-- begin:round9 -->`
and `<!-- end:round9 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from r3common import ROOT
from r9 import ALPHA9, N_TESTS9, OUT9

FIG = ROOT / "docs" / "figures" / "round9_test.png"
README = ROOT / "README.md"
LABELS = {
    "bank_monthly": "54. Bank Nifty monthly",
    "bank_weekly": "55. Bank Nifty weekly",
    "nifty_weekly": "56. Nifty weekly",
    "all_three": "57. All three together",
}
INK, MUTED = "#1f1f1f", "#6b6b6b"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed categorical order


def read(name: str) -> dict[str, Any]:
    return dict(json.loads((OUT9 / name).read_text()))


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def month_name(m: int) -> str:
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{names[m % 100 - 1]} {m // 100}"


def main() -> None:
    rows = [
        "| Test | Months | Return a year | Sharpe | Years up | p (one-sided) | Worst month | At twice the costs | "
        "Makes money? |",
        "|---|---|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    tests = {key: read(f"{key}_test.json") for key in LABELS}
    for key, label in LABELS.items():
        t = tests[key]
        mm = np.array(t["monthly"])
        worst = f"{pct(t['worst_month'])} ({month_name(int(mm[np.argmin(mm[:, 1]), 0]))})"
        rows.append(
            f"| {label} | {month_name(t['first'])} to {month_name(t['last'])} | {pct(t['ann_return'])} | "
            f"{t['sharpe']:.2f} | {t['years_up']} of {t['years']} | {t['p_one_sided']:.4f} | {worst} | "
            f"{pct(t['checks']['double_costs']['ann_return'])} | {'**yes**' if t['passes'] else 'no'} |"
        )
    note = (
        "Returns are per rupee of index notional, summed over the contracts that expire in each month, net of every "
        "cost in the plan, with beta fixed at 0 (no market hedge beyond the daily delta hedge). The bar is a positive "
        f"mean, more than half the calendar years up and p below 0.05 / {N_TESTS9} = {ALPHA9:.6f}."
    )
    extra = []
    for key, t in tests.items():
        c, b = t["checks"], t["beyond_market_at_test_beta"]
        extra.append(
            f"- {LABELS[key][4:]}: {month_name(c['first_half']['from'])} to {month_name(c['first_half']['to'])} "
            f"{pct(c['first_half']['ann_return'])}, after that {pct(c['second_half']['ann_return'])}; "
            f"beyond the market at its test beta of {t['test_beta']:.2f}, {pct(b['ann_return'])} (p = "
            f"{b['p_one_sided']:.3f}); deepest fall {pct(t['max_drawdown'])}."
        )
    body = "\n".join(rows) + "\n\n" + note + "\n\n" + "\n".join(extra)
    (OUT9 / "report.md").write_text("# Round 9 results\n\n" + body + "\n")
    print(body)

    fig, ax = plt.subplots(figsize=(9, 3.6))
    for i, (key, t) in enumerate(tests.items()):
        mm = np.array(t["monthly"])
        x = (mm[:, 0] // 100) + ((mm[:, 0] % 100) - 0.5) / 12
        y = np.cumprod(1 + mm[:, 1])
        ax.plot(x, y, lw=2, color=SERIES[i], label=LABELS[key][4:])
    ax.axhline(1, color=INK, lw=0.8)
    ax.set_xticks(range(2016, 2028, 1))
    ax.set_ylabel("growth of 1 per rupee of notional, net of costs", color=MUTED, fontsize=8)
    ax.set_title(
        "Round 7's frozen hedged straddle on new Indian option series",
        loc="left",
        fontsize=10,
        color=INK,
    )
    ax.tick_params(colors=MUTED, labelsize=7)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout()
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG, dpi=160)

    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round9 -->.*?<!-- end:round9 -->",
        lambda _: f"<!-- begin:round9 -->\n{body}\n<!-- end:round9 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
