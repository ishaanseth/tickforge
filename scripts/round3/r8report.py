"""Tables and a figure for round 8 (docs/round8_plan.md).

    python scripts/round3/r7report.py

Reads results/round8/*_fit.json and *_test.json; writes results/round8/report.md and
docs/figures/round8_test.png, and refreshes the table between the `<!-- begin:round8 -->`
and `<!-- end:round8 -->` markers in README.md.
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
from r8 import ALPHA8, N_TESTS8, OUT8

FIG = ROOT / "docs" / "figures" / "round8_test.png"
README = ROOT / "README.md"
LABELS = {
    "momentum": "48. Momentum",
    "low_vol": "49. Low volatility",
    "delivery": "50. Delivery share (mine)",
    "losers": "51. Last month's losers",
    "near_high": "52. Near the 52-week high",
    "price_level": "53. Cheap or dear shares (mine)",
}
CHECKS = {
    "double_costs": "at twice the costs",
    "2017_2021": "in 2017 to 2021",
    "2022_on": "from 2022",
}
INK, MUTED = "#1f1f1f", "#6b6b6b"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed categorical order


def read(name: str) -> dict[str, Any] | None:
    p = OUT8 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def main() -> None:
    rows = [
        "| Idea | Grid points | Qualify on 2009-2016 | Fit Sharpe | Test return a year | Test Sharpe | "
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
        rows.append(
            f"| {label} | {fit['grid_points']} | {fit['qualifying']} | {fz['sharpe']:.2f} | {pct(t['ann_return'])} | "
            f"{t['sharpe']:.2f} | {t['years_up']} of {t['years']} | {t['p_one_sided']:.3f} | "
            f"{'**yes**' if t['passes'] else 'no'} |"
        )
    note = (
        "Returns are monthly, on capital, net of every cost in the plan, and are what each rule's basket earns "
        "beyond its frozen beta times Nifty futures, after its own Nifty futures short. "
        f"The bar is a positive mean, more than half the test years up and p below 0.05 / {N_TESTS8} = {ALPHA8:.5f}."
    )
    extra = []
    for key, t in tests.items():
        parts = [f"{CHECKS[k]} {pct(v['ann_return'])}" for k, v in t["checks"].items()]
        extra.append(
            f"- {LABELS[key][4:]}: "
            + ", ".join(parts)
            + f"; about {t['held']:.0f} stocks held and {pct(t['turnover'])} of capital traded a year."
        )
    body = "\n".join(rows) + "\n\n" + note + ("\n\n" + "\n".join(extra) if extra else "")
    (OUT8 / "report.md").write_text("# Round 8 results\n\n" + body + "\n")
    print(body)

    if tests:
        fig, ax = plt.subplots(figsize=(9, 3.6))
        for i, (key, t) in enumerate(tests.items()):
            mm = np.array(t["monthly"])
            x = (mm[:, 0] // 100) + ((mm[:, 0] % 100) - 0.5) / 12
            ax.plot(x, np.cumprod(1 + mm[:, 1]), lw=2, color=SERIES[i], label=LABELS[key][4:])
        ax.axhline(1, color=INK, lw=0.8)
        ax.set_xticks(range(2017, 2028, 1))
        ax.set_ylabel("growth of 1 beyond the market, net of costs", color=MUTED, fontsize=8)
        ax.set_title(
            "Frozen round 8 stock-picking rules, beyond the market, 2017 on",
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
        r"<!-- begin:round8 -->.*?<!-- end:round8 -->",
        lambda _: f"<!-- begin:round8 -->\n{body}\n<!-- end:round8 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
