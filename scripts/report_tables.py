"""Renders the real-data results as Markdown tables: results/real/report.md.

Every number comes from results/real/studies.json (scripts/real_studies.py) and,
if present, results/real/forecast.json (scripts/forecast_benchmark.py).

With --readme README.md the same tables are written into the README between
`<!-- begin:NAME -->` and `<!-- end:NAME -->` markers, so the README's real-data
numbers are never typed by hand.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SYMS = ("AAPL", "MSFT", "INTC", "CSCO")
DAYS = (("07302019", "30 Jul"), ("08302019", "30 Aug"))


def table(head: list[str], rows: list[list[str]], align: str | None = None) -> str:
    al = align or "l" + "r" * (len(head) - 1)
    sep = ["---:" if a == "r" else "---" for a in al]
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join(sep) + " |"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def usd(x: float, d: int = 0) -> str:
    return f"{'−' if x < 0 else ''}${abs(x):,.{d}f}"


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def audit(a: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        for date, lab in DAYS:
            r = a[s][date]
            bad = sum(
                r[k]
                for k in (
                    "unknown_refs",
                    "duplicate_adds",
                    "over_executions",
                    "over_cancels",
                    "exec_not_at_best",
                    "crossed_events_regular",
                    "non_monotonic_ts",
                )
            )
            rows.append(
                [
                    f"{s} {lab}",
                    f"{r['events']:,}",
                    f"{r['regular_executes']:,}",
                    f"{r['hidden_trades']:,}",
                    str(bad),
                    "yes" if r["conserved"] else "**no**",
                    f"{r['exec_not_at_front']} ({pct(r['exec_not_at_front'] / max(r['regular_executes'], 1), 2)})",
                ]
            )
    return table(
        [
            "Symbol, day",
            "Messages",
            "Visible executions",
            "Hidden trades",
            "Invariant violations",
            "Shares conserved",
            "Executions not at queue front",
        ],
        rows,
        "lrrrrlr",
    )


def ofi(o: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        r = o[s]
        ins, oos = r["in_sample_r2"], r["out_of_sample_r2"]
        rows.append(
            [s]
            + [f"{ins[k]:.2f}" for k in ("level1", "integrated", "all")]
            + [f"{oos[k]:.2f}" for k in ("level1", "integrated", "all")]
        )
    return table(
        [
            "Symbol",
            "Level 1, 30 Jul (fit)",
            "Integrated, 30 Jul (fit)",
            "10 levels, 30 Jul (fit)",
            "Level 1, 30 Aug (held out)",
            "Integrated, 30 Aug (held out)",
            "10 levels, 30 Aug (held out)",
        ],
        rows,
    )


def microprice(m: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        r = m[s]["next_move_mse_ticks2"]
        c = m[s]["clock_mse_ticks2"][0]
        rows.append(
            [
                s,
                f"{m[s]['adjustment_ticks_spread1'][-1]:+.2f}",
                f"{r['n']:,}",
                f"{100 * (r['weighted_mid'] / r['mid'] - 1):+.1f}%",
                f"{100 * (r['micro_price'] / r['mid'] - 1):+.1f}%",
                f"{100 * (c['micro_price'] / c['mid'] - 1):+.1f}%",
            ]
        )
    return table(
        [
            "Symbol",
            "Adjustment at top imbalance (ticks)",
            "Mid changes scored",
            "Weighted mid vs mid, next change",
            "Micro-price vs mid, next change",
            "Micro-price vs mid, 1 s ahead",
        ],
        rows,
    )


def volatility(v: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        a = v[s]["annualised"]
        rows.append(
            [s, f"{v[s]['mid_changes']:,}"] + [pct(a[k]) for k in ("rv_tick", "rv_5min", "tsrv", "realized_kernel")]
        )
    return table(["Symbol", "Mid changes", "RV, every change", "RV, 5 min", "TSRV", "Realised kernel"], rows)


def propagator(p: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        r = p[s]
        rows.append(
            [
                s,
                f"{r['market_orders']:,}",
                f"{r['sign_acf']['1']:.2f}",
                f"{r['acf_power_law_exponent']:.2f}",
                f"{r['response_ticks']['1']:.2f}",
                f"{r['response_ticks']['300']:.2f}",
                f"{r['propagator_ticks']['1']:.2f}",
                f"{r['propagator_ticks']['300']:.2f}",
                f"{r['response_fit_max_abs_error_ticks']:.3f}",
            ]
        )
    return table(
        [
            "Symbol",
            "Market orders",
            "C(1)",
            "ACF exponent γ",
            "R(1) ticks",
            "R(300) ticks",
            "G(1) ticks",
            "G(300) ticks",
            "Max fit error (ticks)",
        ],
        rows,
    )


def survival(sv: dict[str, Any]) -> str:
    rows = []
    for s, r in sv.items():
        edges = r["ahead_edges"]
        for i in range(len(r["count"])):
            rng = f"{edges[i]:,.0f}-{edges[i + 1]:,.0f}"
            rows.append(
                [
                    f"{s}, {rng} sh ahead",
                    f"{r['count'][i]:,}",
                    pct(r["km_fill"][i][1], 0),
                    pct(r["aj_fill"][i][1], 0),
                    pct(r["aj_cancel"][i][1], 0),
                ]
            )
    return table(
        [
            "Orders joining the best queue",
            "Orders",
            "1 − KM at 10 s (biased)",
            "Fill CIF at 10 s",
            "Cancel CIF at 10 s",
        ],
        rows,
    )


def queue_reactive(q: dict[str, Any]) -> str:
    rows = []
    for key, r in q.items():
        s, date = key.split("_")
        lab = dict(DAYS)[date]
        d, p, sp = r["data"], r["sim_pooled_refill"], r["sim_refill_by_role"]
        rows.append(
            [
                f"{s} {lab}",
                f"{r['theta']:.2f}",
                f"{d['mid_changes_per_hour']:.0f}",
                f"{p['mid_changes_per_hour']:.0f}",
                f"{sp['mid_changes_per_hour']:.0f}",
                f"{d['sign_ac1']:+.2f}",
                f"{p['sign_ac1']:+.2f}",
                f"{sp['sign_ac1']:+.2f}",
            ]
        )
    return table(
        [
            "Symbol, day",
            "θ",
            "Moves/h, data",
            "Moves/h, pooled refill",
            "Moves/h, refill by role",
            "Sign AC(1), data",
            "pooled",
            "by role",
        ],
        rows,
    )


def hawkes(h: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        e, m = h[s]["exponential"], h[s]["sum_of_exponentials"]
        rows.append(
            [
                s,
                f"{h[s]['events']:,}",
                f"{e['ks']:.3f}",
                f"{m['ks']:.3f}",
                f"{e['branching']:.2f}",
                f"{m['branching']:.2f}",
                f"{e['aic'] - m['aic']:,.0f}",
            ]
        )
    return table(
        [
            "Symbol",
            "Events",
            "KS, one exponential",
            "KS, 6 exponentials",
            "Branching, one exp.",
            "Branching, 6 exp.",
            "AIC improvement",
        ],
        rows,
    )


def market_making(mm: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        for name, r in mm[s]["test"].items():
            rows.append(
                [
                    f"{s}, {name}",
                    usd(r["pnl"]),
                    f"{r['fills']:,}",
                    f"{r['volume']:,}",
                    usd(r["pnl_per_100_shares"], 2),
                    usd(r["spread_capture"]),
                    usd(r["inventory_pnl"]),
                    usd(r["rebates"]),
                    f"{r['markout_cents']['1']:+.2f}",
                ]
            )
    return table(
        [
            "Symbol, policy",
            "P&L",
            "Fills",
            "Shares",
            "P&L / 100 sh",
            "Spread capture",
            "Inventory",
            "Rebates",
            "1 s markout (c/sh)",
        ],
        rows,
    )


def transient(t: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        r = t[s]
        c = r["cost_bps"]
        rows.append(
            [
                s,
                f"{r['shares']:,.0f}",
                f"{r['exponential_kernel']['decay_s']:.0f} s",
                f"{r['power_kernel']['exponent']:.2f}",
                f"{c['TWAP']['power']:.2f}",
                f"{c['optimal under exponential']['power']:.2f}",
                f"{c['optimal under power law']['power']:.2f}",
                f"{c['optimal under exponential']['exponential']:.2f}",
            ]
        )
    return table(
        [
            "Symbol",
            "Order (sh)",
            "Exp. decay time",
            "Power-law exponent",
            "TWAP, power-law world",
            "Exp.-optimal, power-law world",
            "Power-optimal, power-law world",
            "Exp.-optimal, exp. world",
        ],
        rows,
    )


def forecast(f: dict[str, Any]) -> str:
    rows = []
    for s in SYMS:
        if s not in f.get("symbols", {}):
            continue
        r = f["symbols"][s]
        for name, m in r["models"].items():
            rows.append(
                [
                    f"{s}, {name}",
                    f"{m['log_loss']:.3f}",
                    pct(m["accuracy"]),
                    f"{m['macro_f1']:.3f}",
                    f"{m.get('fit_seconds', float('nan')):.0f}",
                ]
            )
    return table(["Symbol, model", "Log loss (30 Aug)", "Accuracy", "Macro F1", "Fit time (s)"], rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=Path("results/real"))
    ap.add_argument("--readme", type=Path, default=None)
    a = ap.parse_args()
    st = json.loads((a.results / "studies.json").read_text())
    parts = [
        ("audit", "Replay audit", audit(st["audit"])),
        ("ofi", "Order-flow imbalance: R² of 1 s mid changes", ofi(st["ofi"])),
        ("microprice", "Micro-price: mean squared error relative to the mid, 30 Aug", microprice(st["microprice"])),
        ("volatility", "Volatility, 30 Jul (annualised)", volatility(st["volatility"])),
        ("propagator", "Order-sign memory, response and propagator, 30 Jul", propagator(st["propagator"])),
        ("survival", "Fill and cancel probability by queue position, 30 Jul", survival(st["survival"])),
        ("queue_reactive", "Queue-reactive model vs data", queue_reactive(st["queue_reactive"])),
        ("hawkes", "Hawkes kernels, 12:30-13:00 on 30 Jul", hawkes(st["hawkes_kernels"])),
        ("market_making", "Market making on the held-out day (30 Aug)", market_making(st["market_making"])),
        ("transient", "Transient-impact execution, 30 Jul (cost in bps)", transient(st["transient_execution"])),
    ]
    fc = a.results / "forecast.json"
    if fc.exists():
        parts.append(
            ("forecast", "Mid-move forecasting, trained 30 Jul, tested 30 Aug", forecast(json.loads(fc.read_text())))
        )
    md = "\n\n".join(f"### {h}\n\n{t}" for _, h, t in parts) + "\n"
    (a.results / "report.md").write_text(md)
    print(md)
    if a.readme is not None:
        text = a.readme.read_text()
        for key, _, t in parts:
            pat = re.compile(rf"(<!-- begin:{key} -->\n)(?:.*?\n)?(<!-- end:{key} -->)", re.S)
            body = t.rstrip("\n") + "\n"

            def fill(m: re.Match[str], body: str = body) -> str:
                return m.group(1) + body + m.group(2)

            text, n = pat.subn(fill, text)
            if n:
                print(f"README: updated {key}")
        a.readme.write_text(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
