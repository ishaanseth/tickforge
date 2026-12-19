"""Round 10's long-short stock-futures book under docs/METHOD.md, shared by the rounds from 64 on.

A round gives one round-10 idea (a score of the expiry day's data and a grid with `n`); `stage` runs its data check,
fit (beyond the market, t of at least 2, more than half the years up, at most 10% of months skipped), fit before
costs, or its one test under METHOD rule 4. The book enters at the close of the day after each monthly expiry, the
close after the signal.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pit
import r10
from r3common import excess_over_market, save, summarise
from r10 import FIT10, TEST10, Ctx10, Idea10, Period10

KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")


def series(c: Ctx10, ps: list[Period10], moves: r10.Moves, idea: Idea10, q: dict[str, Any], scale: float,
           beta: float | None, cache: dict[Any, Any]) -> tuple[r10.Run10, np.ndarray, float]:  # fmt: skip
    r = r10.run10(replace(c, cost_scale=scale), ps, moves, idea, q, cache)
    x, b = excess_over_market(r.months, r.net, r.mkt, beta)
    return r, x, b


def run(stage: str, out: Path, name: str, idea: Idea10, alpha: float, c: Ctx10 | None = None,
        fit: tuple[int, int] = FIT10, ps: list[Period10] | None = None,
        moves: r10.Moves | None = None) -> dict[str, Any]:  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    c = c or r10.load10()
    ps = ps if ps is not None else r10.periods10(c)
    fit_ps = [p for p in ps if fit[0] <= p.month <= fit[1]]
    if stage == "check":
        q0 = idea.grid[0]
        counts = [len(r10.scores(c, p, idea, q0)) for p in fit_ps]
        res: dict[str, Any] = {"fit_periods": len(fit_ps), "stocks_median": float(np.median(counts)),
                               "stocks_min": int(min(counts)),
                               "periods_below_4n": sum(1 for n in counts if n < 4 * int(q0["n"]))}  # fmt: skip
        save(out / "data_check.json", res)
        return res
    moves = moves if moves is not None else r10.stock_moves(c, ps)
    cache: dict[Any, Any] = {}
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        rows = []
        for q in idea.grid:
            r, x, b = series(c, fit_ps, moves, idea, q, scale, None, cache)
            st = summarise(r.months, x)
            share = r.skipped / max(len(fit_ps), 1)
            ok = bool(st["t_nw"] >= 2 and st["years_up"] * 2 > st["years"] and share <= r10.MAX_SKIP_FIT)
            rows.append({**q, **{k: st[k] for k in (*KEEP, "t_nw", "mean_month")}, "beta": b, "skipped": r.skipped,
                         "qualifies": ok,
                         "monthly": [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)]})  # fmt: skip
        if stage == "gross":
            save(out / "gross.json", rows)
            return {"grid": rows}
        best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
        save(out / "fit.json", {"grid": rows})
        save(out / "frozen.json", {name: None if best is None else {k: v for k, v in best.items() if k != "monthly"}})
        return {"grid": rows, "frozen": best}
    if stage == "test":
        rule = json.loads((out / "frozen.json").read_text())[name]
        if rule is None:
            raise SystemExit("nothing frozen")
        q = {k: rule[k] for k in idea.grid[0]}
        test_ps = [p for p in ps if TEST10[0] <= p.month <= TEST10[1]]
        beta = float(rule["beta"])
        r, x, _ = series(c, test_ps, moves, idea, q, 1.0, beta, cache)
        _, x15, _ = series(c, test_ps, moves, idea, q, 1.5, beta, cache)
        _, x2, _ = series(c, test_ps, moves, idea, q, 2.0, beta, cache)
        res = {"rule": q, "beta": beta, **pit.judge(r.months, x, x15, alpha)}
        sel = {tag: (r.months >= lo) & (r.months <= hi)
               for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, TEST10[1]))}  # fmt: skip
        res["reported"] = {
            "double_costs": {k: summarise(r.months, x2)[k] for k in KEEP},
            **{tag: {k: summarise(r.months[m], x[m])[k] for k in KEEP} for tag, m in sel.items()},
            "long_side_vs_market": {k: summarise(r.months, r.long - r.mkt)[k] for k in KEEP},
            "short_side_vs_market": {k: summarise(r.months, r.short + r.mkt)[k] for k in KEEP},
            "skipped": r.skipped,
        }
        res["monthly"] = [[int(a), float(v)] for a, v in zip(r.months, x, strict=True)]
        save(out / "test.json", res)
        return res
    raise SystemExit("stage: check | fit | gross | test")


# ------------------------------------------------------------------ reports


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%".replace("-", "−")


def _num(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def report(
    n: int,
    out: Path,
    label: str,
    cols: dict[str, str],
    n_tests: int,
    readme: Path | None,
    fit_years: str = "July 2016 to December 2020",
) -> str:
    """The fit grid (with fit years before costs) and the test if one ran, as Markdown; written to out/report.md and
    between the round's markers in the README."""
    import re

    gross = json.loads((out / "gross.json").read_text())
    fit = json.loads((out / "fit.json").read_text())["grid"]
    head = "| Idea | " + " | ".join(cols.values()) + " | Beyond the market a year | Before costs | Newey-West t | " \
        "Years up | Qualifies? |"  # fmt: skip
    rows = [head, "|---|" + "---:|" * len(cols) + "---:|---:|---:|---:|:---:|"]
    for r, g in zip(fit, gross, strict=True):
        rows.append(f"| {label} | " + " | ".join(str(r[k]) for k in cols) + f" | {_pct(r['ann_return'])} | "
                    f"{_pct(g['ann_return'])} | {_num(r['t_nw'])} | {r['years_up']} of {r['years']} | "
                    f"{'yes' if r['qualifies'] else 'no'} |")  # fmt: skip
    alpha = 0.05 / n_tests
    note = (f"Fit years: monthly stock expiries {fit_years}, beyond the market as round 10 measures it, "
            "with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A "
            "setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of "
            "months skipped.")  # fmt: skip
    body = "\n".join(rows) + "\n\n" + note
    tpath = out / "test.json"
    if tpath.exists():
        t = json.loads(tpath.read_text())
        rep = t["reported"]
        trows = [
            "| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |",
            "|---|---:|---:|---:|---:|",
            f"| **The frozen rule** | **{_pct(t['ann_return'])}** | **{_num(t['sharpe'])}** | "
            f"**{t['p_one_sided']:.4f}** | **{t['years_up']} of {t['years']}** |",
        ]
        for k, lab in (("double_costs", "Twice the costs"), ("2021_2023", "2021 to 2023"), ("2024_on", "2024 on"),
                       ("long_side_vs_market", "Long side"), ("short_side_vs_market", "Short side")):  # fmt: skip
            v = rep[k]
            trows.append(f"| {lab} | {_pct(v['ann_return'])} | {_num(v['sharpe'])} | {v['p_one_sided']:.4f} | "
                         f"{v['years_up']} of {v['years']} |")  # fmt: skip
        verdict = "passes" if t["passes"] else "fails"
        body += ("\n\n" + "\n".join(trows) + f"\n\nThe bar is p below 0.05 / {n_tests} = {alpha:.6f} by both "
                 f"Newey-West and a block bootstrap (p {t['p_bootstrap']:.4f}), with a positive mean at 1.5 times "
                 f"the costs; the rule {verdict}.")  # fmt: skip
    else:
        body += f" Nothing qualified, so nothing was tested; the bar would have been p below {alpha:.6f}."
    (out / "report.md").write_text(f"# Round {n} results\n\n{body}\n")
    if readme is None:
        return body
    text = readme.read_text()
    block = f"<!-- begin:round{n} -->\n{body}\n<!-- end:round{n} -->"
    new = re.sub(rf"<!-- begin:round{n} -->.*?<!-- end:round{n} -->", lambda _: block, text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)
    return body
