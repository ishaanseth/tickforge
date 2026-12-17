"""Tables and a figure for round 3 (docs/round3_plan.md).

    python scripts/round3/r3report.py

Reads results/round3/*_fit.json, frozen.json and *_test.json; writes
results/round3/report.md and docs/figures/round3_test.png, and refreshes the table
between the `<!-- begin:round3 -->` and `<!-- end:round3 -->` markers in README.md.
It also reruns the frozen momentum rule at half and double its assumed cost,
and reports each tested idea on the years after its source paper's sample.
"""

from __future__ import annotations

import json
import re
from typing import Any

import matplotlib as mpl

mpl.use("Agg")
import ideas
import matplotlib.pyplot as plt
import numpy as np
from r3common import ALPHA, MOM_HOLD_PER_MONTH, N_IDEAS, OUT, ROOT, TEST_START, load, series, summarise

FIG = ROOT / "docs" / "figures" / "round3_test.png"
README = ROOT / "README.md"
LABELS = {
    "indmom": "Industry momentum",
    "indrev": "Industry short-term reversal",
    "rmmom": "Risk-managed momentum",
    "vmmkt": "Volatility-managed market (vs the market)",
    "resmom": "Crash-aware residual industry momentum (mine)",
}
SAMPLE_END = {"rmmom": 2011, "vmmkt": 2015}  # last year studied by the source paper
INK, MUTED = "#1f1f1f", "#6b6b6b"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed categorical order


def read(name: str) -> dict[str, Any] | None:
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def main() -> None:
    rows = [
        "| Idea | Grid points | Qualify on 1926-99 | Fit Sharpe | Test return a year | Test Sharpe | "
        "Test years up | p (one-sided) | Makes money? |",
        "|---|---:|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    tests: dict[str, dict[str, Any]] = {}
    for key, label in LABELS.items():
        fit = read(f"{key}_fit.json")
        assert fit is not None, key
        fz = fit["frozen"]
        t = read(f"{key}_test.json")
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
        "Returns are net of every cost in the plan; for the volatility-managed market they are what it earns "
        f"beyond the frozen beta times the market. The bar is a positive mean, more than half the test years up "
        f"and p below 0.05 / {N_IDEAS} = {ALPHA:.4f}."
    )
    extra = []
    data = load()
    hi = int(data.dates[-1])
    frozen = json.loads((OUT / "frozen.json").read_text())
    for key, end in SAMPLE_END.items():
        if key not in tests:
            continue
        _, fn, vs = ideas.IDEAS[key]
        daily = fn(data, tests[key]["rule"])
        m, r, _ = series(data, daily, (end + 1) * 10000 + 101, hi, vs, frozen[key]["beta"])
        s = summarise(m, r)
        extra.append(
            f"- {LABELS[key]}, {end + 1} on (after the paper's sample): {pct(s['ann_return'])} a year, "
            f"Sharpe {s['sharpe']:.2f}, p {s['p_one_sided']:.3f}."
        )
    if "rmmom" in tests:
        for mult in (0.5, 2.0):
            rule = {**tests["rmmom"]["rule"], "hold_cost": MOM_HOLD_PER_MONTH * mult}
            m, r, _ = series(data, ideas.rmmom(data, rule), TEST_START, hi, False)
            s = summarise(m, r)
            extra.append(
                f"- Risk-managed momentum at {mult:g} times the assumed cost: {pct(s['ann_return'])} a year, "
                f"p {s['p_one_sided']:.4f}."
            )
    table = "\n".join(rows)
    body = table + "\n\n" + note + ("\n\n" + "\n".join(extra) if extra else "")
    (OUT / "report.md").write_text("# Round 3 results\n\n" + body + "\n")
    print(body)

    if tests:
        fig, ax = plt.subplots(figsize=(9, 3.6))
        for i, (key, t) in enumerate(tests.items()):
            mm = np.array(t["monthly"])
            x = (mm[:, 0] // 100) + ((mm[:, 0] % 100) - 0.5) / 12
            ax.plot(x, np.cumprod(1 + mm[:, 1]), lw=2, color=SERIES[i], label=LABELS[key])
        ax.axhline(1, color=INK, lw=0.8)
        ax.set_ylabel("growth of $1, net of costs", color=MUTED, fontsize=8)
        ax.set_title("Frozen round 3 rules on the test years, 2000 on", loc="left", fontsize=10, color=INK)
        ax.tick_params(colors=MUTED, labelsize=7)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.legend(frameon=False, fontsize=7, loc="upper left")
        fig.tight_layout()
        FIG.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(FIG, dpi=160)

    text = README.read_text()
    new = re.sub(
        r"<!-- begin:round3 -->.*?<!-- end:round3 -->",
        lambda _: f"<!-- begin:round3 -->\n{body}\n<!-- end:round3 -->",
        text,
        flags=re.DOTALL,
    )
    if new != text:
        README.write_text(new)


if __name__ == "__main__":
    main()
