"""Tables and a figure for round 2 (docs/round2_plan.md).

    python scripts/round2/report.py

Reads results/round2/*_fit.json, frozen.json and *_test.json; writes
results/round2/report.md and docs/figures/round2_test.png, and refreshes the table
between the `<!-- begin:round2 -->` and `<!-- end:round2 -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from typing import Any

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from common import N_IDEAS, OUT, ROOT, TEST_DAYS

FIG = ROOT / "docs" / "figures" / "round2_test.png"
README = ROOT / "README.md"
IDEAS = [
    ("auction_close", "Closing auction imbalance"),
    ("auction_open", "Opening auction imbalance"),
    ("leadlag", "Index lead-lag"),
    ("flow", "Intraday flow momentum or reversal"),
    ("latemom", "Late-day momentum or reversal, out in the close"),
]
INK, MUTED, BAR = "#1f1f1f", "#6b6b6b", "#3d6fb6"


def money(x: float) -> str:
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def load(name: str) -> dict[str, Any] | None:
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else None


def main() -> None:
    rows = [
        "| Idea | Grid points | Qualify on fit days | Fit P&L of chosen rule | Test P&L | "
        "Test days > 0 | p (one-sided) | Makes money? |",
        "|---|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    tests: dict[str, dict[str, Any]] = {}
    for key, label in IDEAS:
        fit = load(f"{key}_fit.json")
        assert fit is not None, key
        fz = fit["frozen"]
        test = load(f"{key}_test.json")
        if fz is None:
            rows.append(f"| {label} | {fit['grid_points']:,} | 0 | not tested | | | | no |")
            continue
        fit_pnl = money(sum(fz["fit_daily"]))
        if test is None:
            rows.append(f"| {label} | {fit['grid_points']:,} | {fit['qualifying']} | {fit_pnl} | pending | | | |")
            continue
        tests[key] = test
        rows.append(
            f"| {label} | {fit['grid_points']:,} | {fit['qualifying']} | {fit_pnl} | "
            f"{money(test['total'])} | {test['days_up']} of {len(test['days'])} | "
            f"{test['p_one_sided']:.3f} | {'yes' if test['passes'] else 'no'} |"
        )
    table = "\n".join(rows)
    note = (
        f'P&L in dollars after every fee, with no rebate. The bar for "makes money" is a '
        f"positive total, more than half the test days up and p below 0.05 / {N_IDEAS} = "
        f"{0.05 / N_IDEAS:.4f}."
    )
    (OUT / "report.md").write_text(f"# Round 2 results\n\n{table}\n\n{note}\n")

    if tests:
        fig, axs = plt.subplots(1, len(tests), figsize=(5.2 * len(tests), 3.2), squeeze=False, sharey=False)
        for ax, (key, t) in zip(axs[0], tests.items(), strict=True):
            d = np.array(t["daily"])
            ax.bar(range(len(d)), d, color=BAR, width=0.7)
            ax.axhline(0, color=INK, lw=0.8)
            ax.set_xticks(range(len(d)), [x[2:] for x in t["days"]], rotation=60, fontsize=7)
            ax.set_title(dict(IDEAS)[key], loc="left", fontsize=10, color=INK)
            ax.set_ylabel("P&L per day ($)", color=MUTED, fontsize=8)
            ax.tick_params(colors=MUTED, labelsize=7)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            ax.text(
                0.99,
                0.97,
                f"total {money(t['total'])}, p = {t['p_one_sided']:.2f}",
                transform=ax.transAxes,
                ha="right",
                va="top",
                fontsize=8,
                color=INK,
            )
        fig.tight_layout()
        FIG.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(FIG, dpi=150)

    text = README.read_text()
    new, n = re.subn(
        r"<!-- begin:round2 -->.*?<!-- end:round2 -->",
        f"<!-- begin:round2 -->\n{table}\n<!-- end:round2 -->",
        text,
        flags=re.S,
    )
    if n:
        README.write_text(new)
    print(table)
    print(note)
    assert all(t["days"] == TEST_DAYS for t in tests.values())


if __name__ == "__main__":
    main()
