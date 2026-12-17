"""Tables and a figure for round 5 (docs/round5_plan.md).

    python scripts/round3/r5report.py

Reads results/round5/*_fit.json and *_test.json; writes results/round5/report.md and
docs/figures/round5_test.png, and refreshes the table between the `<!-- begin:round5 -->`
and `<!-- end:round5 -->` markers in README.md.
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
from r5common import ALPHA5, N_TESTS5, OUT5

FIG = ROOT / "docs" / "figures" / "round5_test.png"
README = ROOT / "README.md"
LABELS = {
    "weekday": "19. One weekday only",
    "overnight_intraday": "20. Overnight or intraday",
    "turn_of_month": "21. Turn of the month",
    "expiry": "22. Monthly expiry",
    "pre_holiday": "23. Before holidays",
    "halloween": "24. Halloween",
    "tsmom": "25. Time-series momentum",
    "moving_average": "26. Moving average",
    "big_fall": "27. Buying after a big fall (mine)",
    "bank_vs_nifty": "28. Bank Nifty against Nifty (mine)",
    "vol_managed": "29. Volatility-managed",
    "follow_us": "30. Following the US",
    "gaps": "31. Opening gaps (mine)",
    "high_vix": "32. High India VIX",
}
CHECKS = {
    "double_costs": "at twice the costs",
    "carry_3pct": "at a 3% carry",
    "carry_7pct": "at a 7% carry",
    "2017_2021": "in 2017 to 2021",
    "2022_on": "from 2022",
}
INK, MUTED = "#1f1f1f", "#6b6b6b"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed categorical order


def read(name: str) -> dict[str, Any] | None:
    p = OUT5 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def main() -> None:
    rows = [
        "| Idea | Grid points | Qualify on 2007-2016 | Fit Sharpe | Test return a year | Test Sharpe | "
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
        "Returns are net of every cost in the plan and are what each rule earns beyond its frozen beta times "
        "Nifty futures. The bar is a positive mean, more than half the test years up and "
        f"p below 0.05 / {N_TESTS5} = {ALPHA5:.4f}."
    )
    extra = []
    for key, t in tests.items():
        parts = [f"{CHECKS[k]} {pct(v['ann_return'])}" for k, v in t["checks"].items()]
        extra.append(f"- {LABELS[key][4:]}: " + ", ".join(parts) + ".")
    body = "\n".join(rows) + "\n\n" + note + ("\n\n" + "\n".join(extra) if extra else "")
    (OUT5 / "report.md").write_text("# Round 5 results\n\n" + body + "\n")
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
        ax.set_title("Frozen round 5 rules on Nifty futures, 2017 on", loc="left", fontsize=10, color=INK)
        ax.tick_params(colors=MUTED, labelsize=7)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.legend(frameon=False, fontsize=7, loc="upper left")
        fig.tight_layout()
        FIG.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(FIG, dpi=160)

    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round5 -->.*?<!-- end:round5 -->",
        lambda _: f"<!-- begin:round5 -->\n{body}\n<!-- end:round5 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
