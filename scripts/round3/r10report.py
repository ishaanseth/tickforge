"""Tables and a figure for round 10 (docs/round10_plan.md).

    python scripts/round3/r10report.py

Reads results/round10/*_fit.json and *_test.json; writes results/round10/report.md and
docs/figures/round10_test.png, and refreshes the table between the `<!-- begin:round10 -->`
and `<!-- end:round10 -->` markers in README.md.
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
from r10 import ALPHA10, N_TESTS10, OUT10

FIG = ROOT / "docs" / "figures" / "round10_test.png"
README = ROOT / "README.md"
LABELS = {
    "iv_spread": "58. Call-put volatility spread",
    "skew": "59. Put skew",
    "oi_buildup": "60. Open-interest build-up (desk rule)",
    "calendar": "61. Futures calendar spread (mine)",
    "pcr": "62. Put-call ratio (desk rule)",
}
CHECKS = {
    "double_costs": "at twice the costs",
    "2021_2023": "in 2021 to 2023",
    "2024_on": "from 2024",
    "raw": "with no market adjustment",
    "long_side_vs_market": "long side against the market",
    "short_side_vs_market": "short side against the market",
}
INK, MUTED = "#1f1f1f", "#6b6b6b"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed categorical order


def read(name: str) -> dict[str, Any] | None:
    p = OUT10 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def main() -> None:
    rows = [
        "| Idea | Grid points | Qualify on 2016-2020 | Fit Sharpe | Test return a year | Test Sharpe | "
        "Test years up | p (one-sided) | Makes money? |",
        "|---|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    tests: dict[str, dict[str, Any]] = {}
    for key, label in LABELS.items():
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        fz, t = fit["frozen"], read(f"{key}_test.json")
        if fz is None or t is None:
            rows.append(f"| {label} | {fit['grid_points']} | {fit['qualifying']} | not tested | | | | | no |")
            continue
        tests[key] = t
        row = (
            f"| {label} | {fit['grid_points']} | {fit['qualifying']} | {fz['sharpe']:.2f} | {pct(t['ann_return'])} | "
            f"{t['sharpe']:.2f} | {t['years_up']} of {t['years']} | {t['p_one_sided']:.3f} | "
            f"{'**yes**' if t['passes'] else 'no'} |"
        )
        rows.append(row.replace("| -", "| −"))
    note = (
        "Returns are one per monthly expiry, per rupee of the long side of a long-short book in stock futures, net of "
        "every cost in the plan, and are what each rule earns beyond its frozen beta times Nifty futures. "
        f"The bar is a positive mean, more than half the test years up and p below 0.05 / {N_TESTS10} = {ALPHA10:.6f}."
    )
    extra = []
    for key, t in tests.items():
        parts = [f"{CHECKS[k]} {pct(v['ann_return'])}" for k, v in t["checks"].items()]
        extra.append(f"- {LABELS[key][4:]}: " + ", ".join(parts) + ".")
    body = "\n".join(rows) + "\n\n" + note + ("\n\n" + "\n".join(extra) if extra else "")
    (OUT10 / "report.md").write_text("# Round 10 results\n\n" + body + "\n")
    print(body)

    if tests:
        fig, ax = plt.subplots(figsize=(9, 3.6))
        for i, (key, t) in enumerate(tests.items()):
            mm = np.array(t["monthly"])
            x = (mm[:, 0] // 100) + ((mm[:, 0] % 100) - 0.5) / 12
            ax.plot(x, np.cumprod(1 + mm[:, 1]), lw=2, color=SERIES[i], label=LABELS[key][4:])
        ax.axhline(1, color=INK, lw=0.8)
        ax.set_xticks(range(2021, 2028, 1))
        ax.set_ylabel("growth of 1 beyond the market, net of costs", color=MUTED, fontsize=8)
        ax.set_title(
            "Frozen round 10 rule in stock futures, beyond the market, 2021 on",
            loc="left",
            fontsize=10,
            color=INK,
        )
        ax.tick_params(colors=MUTED, labelsize=7)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        if len(tests) > 1:
            ax.legend(frameon=False, fontsize=7, loc="upper left")
        fig.tight_layout()
        FIG.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(FIG, dpi=160)

    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round10 -->.*?<!-- end:round10 -->",
        lambda _: f"<!-- begin:round10 -->\n{body}\n<!-- end:round10 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
