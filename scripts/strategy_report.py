"""Tables and a figure for the frozen market-making rules on the untouched test days.

    python scripts/strategy_report.py   # reads results/strategy/{frozen,test}.json

Writes results/strategy/report.md, results/strategy/summary.json and
docs/figures/real_strategy.png, and refreshes the table between the
`<!-- begin:strategy -->` and `<!-- end:strategy -->` markers in README.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path("results/strategy")
FIG = Path("docs/figures/real_strategy.png")
README = Path("README.md")
TIERS = ("none", "low", "mid", "top")
TIER_LABEL = {"none": "no rebate", "low": "$0.0015", "mid": "$0.0020", "top": "$0.00305"}


def day_label(d: str) -> str:
    return f"{d[4:]}-{d[:2]}-{d[2:4]}"


def main() -> None:
    frozen = json.loads((OUT / "frozen.json").read_text())
    test = json.loads((OUT / "test.json").read_text())
    days = frozen["test_days"]
    summary: dict[str, Any] = {}
    lines = [
        "| Stock | Latency | Passed 30 Aug | "
        + " | ".join(f"Test P&L, {TIER_LABEL[t]}" for t in TIERS)
        + " | Days > 0 (top) | Fills | Baseline P&L (top) |",
        "|---|---:|:---:|" + "---:|" * len(TIERS) + "---:|---:|---:|",
    ]
    for key, rule in frozen["rules"].items():
        sym, lat = key.split("/")
        runs = [test[f"{d}/{key}"] for d in days]
        base = [test[f"{d}/{key}/baseline"] for d in days]
        tot = {t: float(sum(r["pnl"][t] for r in runs)) for t in TIERS}
        daily_top = [r["pnl"]["top"] for r in runs]
        summary[key] = {
            "passed_validation": rule["passed_validation"],
            "test_pnl": tot,
            "test_edge": {t: float(sum(r["edge"][t] for r in runs)) for t in TIERS},
            "daily_pnl_top": daily_top,
            "fills": int(sum(r["fills"] for r in runs)),
            "volume": int(sum(r["volume"] for r in runs)),
            "baseline_pnl_top": float(sum(b["pnl"]["top"] for b in base)),
            "params": rule["params"],
        }
        lines.append(
            f"| {sym} | {int(lat) // 1000} us | {'yes' if rule['passed_validation'] else 'no'} | "
            + " | ".join(f"{tot[t]:,.0f}" for t in TIERS)
            + f" | {sum(p > 0 for p in daily_top)} of {len(days)} | {summary[key]['fills']:,}"
            + f" | {summary[key]['baseline_pnl_top']:,.0f} |"
        )
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    if README.exists():
        pat = re.compile(r"(<!-- begin:strategy -->\n).*?(<!-- end:strategy -->)", re.S)
        text = README.read_text()
        README.write_text(pat.sub(lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2), text))
    print("\n".join(lines))

    keys = list(frozen["rules"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    x = np.arange(len(keys))
    w = 0.8 / len(days)
    colors = ["#2a78d6", "#1f9d8b", "#d9822b", "#8f5cc2", "#5b6b7f"]
    for ax, tier in zip(axes, ("low", "top"), strict=True):
        for j, d in enumerate(days):
            v = [test[f"{d}/{k}"]["pnl"][tier] for k in keys]
            ax.bar(x + (j - (len(days) - 1) / 2) * w, v, w * 0.9, color=colors[j % len(colors)], label=day_label(d))
        ax.axhline(0, color="#888", lw=0.8)
        ax.set_xticks(x, [f"{k.split('/')[0]}\n{int(k.split('/')[1]) // 1000} us" for k in keys], fontsize=8)
        ax.set_title(f"Rebate {TIER_LABEL[tier]} per share", fontsize=10)
        ax.grid(axis="y", color="#ddd", lw=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Daily P&L after fees, $ (100-share lots)")
    axes[1].legend(fontsize=7, frameon=False, ncol=1, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.suptitle("Frozen queue-aware maker rules on five untouched Nasdaq days (09:45-15:45)", fontsize=11)
    fig.tight_layout()
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG, dpi=150)


if __name__ == "__main__":
    main()
