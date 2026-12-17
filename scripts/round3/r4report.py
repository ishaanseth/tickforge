"""Tables and a figure for round 4 (docs/round4_plan.md).

    python scripts/round3/r4report.py

Reads results/round4/*_fit.json, frozen.json and *_test.json; writes
results/round4/report.md and docs/figures/round4_test.png, and refreshes the table
between the `<!-- begin:round4 -->` and `<!-- end:round4 -->` markers in README.md.
It also reruns the frozen factor rules at half and double the assumed holding cost,
and reports ideas 15 and 16 on the years after their papers' samples.
"""

from __future__ import annotations

import json
import re
from typing import Any

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import r4ideas
from r3common import ROOT, summarise
from r4common import ALPHA4, N_IDEAS4, OUT4, TEST_START4, load4, series4

FIG = ROOT / "docs" / "figures" / "round4_test.png"
README = ROOT / "README.md"
LABELS = {
    "tsmom": "Time-series momentum on regional markets (vs the market)",
    "facmom": "Factor momentum",
    "gated": "State-gated momentum",
    "usled": "US-led factor timing (mine)",
}
AFTER_PAPER = {"tsmom": 2010, "facmom": 2019}  # first year after the source papers' samples
INK, MUTED = "#1f1f1f", "#6b6b6b"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed categorical order


def read(name: str) -> dict[str, Any] | None:
    p = OUT4 / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def main() -> None:
    rows = [
        "| Idea | Grid points | Qualify on 1990-2006 | Fit Sharpe | Test return a year | Test Sharpe | "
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
            f"{t['sharpe']:.2f} | {t['years_up']} of {t['years']} | {t['p_one_sided']:.4f} | "
            f"{'**yes**' if t['passes'] else 'no'} |"
        )
    note = (
        "Returns are net of every cost in the plan; for time-series momentum they are what it earns beyond the "
        "frozen beta times the equal-weighted regional market. The bar is a positive mean, more than half the test "
        f"years up and p below 0.05 / {N_IDEAS4} = {ALPHA4:.4f}."
    )
    extra = []
    data = load4()
    hi = int(data.dates[-1])
    frozen = json.loads((OUT4 / "frozen.json").read_text())
    for key, start in AFTER_PAPER.items():
        if key not in tests:
            continue
        _, fn, vs = r4ideas.IDEAS[key]
        m, r, _ = series4(data, fn(data, tests[key]["rule"]), start * 10000 + 101, hi, vs, frozen[key]["beta"])
        s = summarise(m, r)
        extra.append(
            f"- {LABELS[key]}, {start} on (after the papers' samples): {pct(s['ann_return'])} a year, "
            f"Sharpe {s['sharpe']:.2f}, p {s['p_one_sided']:.3f}."
        )
    base = r4ideas.FAC_HOLD.copy()
    for key in ("facmom", "gated"):
        if key not in tests:
            continue
        _, fn, _ = r4ideas.IDEAS[key]
        for mult in (0.5, 2.0):
            r4ideas.FAC_HOLD = base * mult
            m, r, _ = series4(data, fn(data, tests[key]["rule"]), TEST_START4, hi, False)
            s = summarise(m, r)
            extra.append(
                f"- {LABELS[key]} at {mult:g} times the assumed holding cost: {pct(s['ann_return'])} a year, "
                f"p {s['p_one_sided']:.4f}."
            )
        r4ideas.FAC_HOLD = base
    body = "\n".join(rows) + "\n\n" + note + ("\n\n" + "\n".join(extra) if extra else "")
    (OUT4 / "report.md").write_text("# Round 4 results\n\n" + body + "\n")
    print(body)

    if tests:
        fig, ax = plt.subplots(figsize=(9, 3.6))
        for i, (key, t) in enumerate(tests.items()):
            mm = np.array(t["monthly"])
            x = (mm[:, 0] // 100) + ((mm[:, 0] % 100) - 0.5) / 12
            ax.plot(x, np.cumprod(1 + mm[:, 1]), lw=2, color=SERIES[i], label=LABELS[key])
        ax.axhline(1, color=INK, lw=0.8)
        ax.set_xticks(range(2008, 2027, 2))
        ax.set_ylabel("growth of $1, net of costs", color=MUTED, fontsize=8)
        ax.set_title("Frozen round 4 rules on the test years, 2007 on", loc="left", fontsize=10, color=INK)
        ax.tick_params(colors=MUTED, labelsize=7)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.legend(frameon=False, fontsize=7, loc="upper left")
        fig.tight_layout()
        FIG.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(FIG, dpi=160)

    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round4 -->.*?<!-- end:round4 -->",
        lambda _: f"<!-- begin:round4 -->\n{body}\n<!-- end:round4 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
