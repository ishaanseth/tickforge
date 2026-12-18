"""Round 62: four weak edges held together (docs/round62_plan.md), idea 126.

A risk-weighted book of round 12's dearest stock options (K 20), round 59's book away from max pain (D 1, N 20),
round 61's month winners on the last day (N 20) and round 56's ETF switching (6 months, top 1, over cash).

Usage: python r62.py fit | test
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from typing import Any

import numpy as np
import r10
import r12
import r56
import r59
import r61
from r3common import ROOT, monthly, save, summarise

OUT62 = ROOT / "results" / "round62"
N_TESTS62 = 126  # 125 tests in rounds 1 to 61 and the fund test, 1 idea here
ALPHA62 = 0.05 / N_TESTS62
PARTS = ("dearest_options", "away_from_max_pain", "month_winners", "etf_switching")
FIT62 = (201607, 202012)
TEST62 = (202101, 202611)
KEEP = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")

Series = dict[int, float]  # yyyymm -> return


def inverse_vol_weights(parts: dict[str, Series], lo: int, hi: int) -> dict[str, float]:
    """Each part's 1 / standard deviation of its monthly returns in [lo, hi], scaled to add up to 1."""
    inv = {}
    for k, s in parts.items():
        x = np.array([v for m, v in s.items() if lo <= m <= hi])
        inv[k] = 1.0 / float(np.std(x, ddof=1))
    tot = sum(inv.values())
    return {k: v / tot for k, v in inv.items()}


def combine(parts: dict[str, Series], w: dict[str, float], lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    """(months, returns): the weighted sum of the parts each month in [lo, hi]; a missing part adds zero."""
    months = sorted({m for s in parts.values() for m in s if lo <= m <= hi})
    x = [sum(w[k] * parts[k].get(m, 0.0) for k in parts) for m in months]
    return np.array(months, dtype=np.int64), np.array(x)


def correlations(parts: dict[str, Series], lo: int, hi: int) -> dict[str, float]:
    keys = list(parts)
    out = {}
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            ms = sorted(m for m in set(parts[a]) & set(parts[b]) if lo <= m <= hi)
            x, y = np.array([parts[a][m] for m in ms]), np.array([parts[b][m] for m in ms])
            out[f"{a}~{b}"] = float(np.corrcoef(x, y)[0, 1])
    return out


def build(scale: float = 1.0) -> dict[str, Series]:
    """Each part's monthly net return over July 2016 to November 2026."""
    lo, hi = FIT62[0], TEST62[1]
    c = r10.load10()
    out: dict[str, Series] = {}
    ps = r12.periods12(c)
    run = r12.Run12(c, r12.load_book(c, ps), r12.Costs(scale), {})
    res = r12.run_idea(run, r12.window(ps, lo, hi), r12.IDEAS12["dearest"], {"k": 20})
    out["dearest_options"] = {int(m): float(v) for m, v in zip(res.months, res.net, strict=True)}
    ms59 = r59.months59(c, r59.read_opts(c), 1)
    out["away_from_max_pain"] = {int(m): float(v) for m, v in r59.run59(ms59, -1, lo, hi, scale)["series"]}
    ms61 = r61.months61(c, "month")
    out["month_winners"] = {int(m): float(v) for m, v in r61.run61(ms61, 20, lo, hi, scale)["series"]}
    d = r56.load()
    daily, _ = r56.book56(d, 6, 1, scale=scale)
    mo, x = monthly(d.dates, daily, lo * 100 + 1, hi * 100 + 31)
    out["etf_switching"] = {int(m): float(v) for m, v in zip(mo, x, strict=True)}
    return out


def part_stats(parts: dict[str, Series], lo: int, hi: int) -> dict[str, Any]:
    out = {}
    for k, s in parts.items():
        ms = sorted(m for m in s if lo <= m <= hi)
        st = summarise(np.array(ms, dtype=np.int64), np.array([s[m] for m in ms]))
        out[k] = {q: st[q] for q in (*KEEP, "t_nw")}
    return out


def main(stage: str) -> None:
    OUT62.mkdir(parents=True, exist_ok=True)
    parts = build()
    if stage == "fit":
        w = inverse_vol_weights(parts, *FIT62)
        s = summarise(*combine(parts, w, *FIT62))
        ok = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"])
        res = {"weights": w, **s, "qualifies": ok, "parts": part_stats(parts, *FIT62),
               "correlations": correlations(parts, *FIT62)}  # fmt: skip
        save(OUT62 / "fit.json", res)
        save(OUT62 / "frozen.json", {"weights": w if ok else None})
        print(json.dumps({k: res[k] for k in ("weights", "ann_return", "sharpe", "t_nw", "years_up", "qualifies")}))
        print(json.dumps(res["parts"], indent=1))
        print(json.dumps(res["correlations"], indent=1))
    elif stage == "test":
        w = json.loads((OUT62 / "frozen.json").read_text())["weights"]
        if w is None:
            raise SystemExit("nothing frozen")
        mo, x = combine(parts, w, *TEST62)
        s = summarise(mo, x)
        twice = build(2.0)
        pick: Callable[[dict[str, Any]], dict[str, Any]] = lambda st: {k: st[k] for k in KEEP}  # noqa: E731
        checks: dict[str, Any] = {"double_costs": pick(summarise(*combine(twice, w, *TEST62)))}
        for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
            checks[tag] = pick(summarise(*combine(parts, w, lo, hi)))
        checks["parts"] = part_stats(parts, *TEST62)
        checks["correlations"] = correlations(parts, *TEST62)
        passes = bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA62)
        out: dict[str, Any] = {"weights": w, **s, "bar": ALPHA62, "passes": passes, "checks": checks,
                               "monthly": [[int(a), float(b)] for a, b in zip(mo, x, strict=True)]}  # fmt: skip
        save(OUT62 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years", "passes")})
        print(json.dumps(checks, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
