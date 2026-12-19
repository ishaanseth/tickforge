"""Round 88: a learned combination of the stock-futures scores (docs/round88_plan.md), idea 172.

At each monthly expiry, 28 earlier scores are ranked across stocks; a ridge regression or gradient-boosted trees,
fitted on the previous 36 periods only, predicts the next period's return rank, and round 10's book buys the highest
predictions and sells the lowest.

Usage: python r88.py features | check | fit | gross | test
"""

from __future__ import annotations

import json
import math
import pickle
import sys
from typing import Any

import futbook
import longfo
import numpy as np
import r8
import r10
import r19
import r64
import r65
import r66
import r67
import r68
import r69
import r70
import r71
import r72
import r73
import r74
import r75
import r76
import r78
import r81
import r82
import r87
from r3common import ROOT, save
from r9 import DATA9
from r10 import Ctx10, Here, Idea10, Period10, grid

OUT88 = ROOT / "results" / "round88"
CACHE88 = DATA9 / "feat88.pkl"
N_TESTS88 = 172  # 171 tests to round 87, 1 idea here
ALPHA88 = 0.05 / N_TESTS88
FIT88 = (201402, 202012)
FIRST_TRAIN = 201102
TRAIN = 36
MODELS = ("ridge", "trees")

Feature = tuple[Idea10, dict[str, Any]]
Table = dict[int, dict[str, dict[str, float]]]  # period month -> feature -> symbol -> score


def features(c: Ctx10) -> dict[str, Feature]:
    fno = {s for day in c.fut for s in day}
    dates = r8.load().dates
    value = r19.value_by_symbol(dates, fno, "value", "value81_long.pkl")
    i81 = r81.make_ideas(r81.option_values(c), value, dates)
    i82 = r82.make_ideas(r78.panel(c), value, dates)
    out: dict[str, Feature] = {
        "vol_spread": (r64.IDEA64, {"days": 63}),
        "calm": (r65.IDEA65, {"days": 63}),
        "basis_momentum": (r73.IDEA73, {}),
        "dear": (r76.IDEA76, {}),
    }
    for mod in (r66.IDEAS66, r67.IDEAS67, r68.IDEAS68, r69.IDEAS69, r70.IDEAS70, r71.IDEAS71, r72.IDEAS72,
                r74.IDEAS74, r75.IDEAS75, i81, i82, r87.IDEAS87):  # fmt: skip
        for name, idea in mod.items():
            if name == "low_churn":  # measured price, which "dear" already is
                continue
            out[name] = (idea, {k: idea.grid[0][k] for k in idea.keys})
    return out


def table(c: Ctx10, ps: list[Period10]) -> Table:
    if CACHE88.exists():
        out: Table = pickle.loads(CACHE88.read_bytes())  # noqa: S301 - written by this script
        return out
    feats = features(c)
    out = {}
    for k, p in enumerate(ps):
        out[p.month] = {name: r10.scores(c, p, idea, q) for name, (idea, q) in feats.items()}
        if k % 20 == 0:
            print("features", p.month, file=sys.stderr)
    CACHE88.write_bytes(pickle.dumps(out))
    return out


def ranks(sc: dict[str, float], syms: list[str]) -> np.ndarray:
    """Cross-sectional rank scaled to -0.5..0.5 for each of syms; 0 where missing."""
    have = [s for s in syms if s in sc and math.isfinite(sc[s])]
    out = np.zeros(len(syms))
    if len(have) < 2:
        return out
    order = sorted(have, key=lambda s: (sc[s], s))
    pos = {s: i / (len(order) - 1) - 0.5 for i, s in enumerate(order)}
    for j, s in enumerate(syms):
        if s in pos:
            out[j] = pos[s]
    return out


def design(tab: Table, month: int, syms: list[str]) -> np.ndarray:
    names = sorted(next(iter(tab.values())))
    return np.column_stack([ranks(tab[month][n], syms) for n in names])


def make_model(kind: str) -> Any:
    if kind == "ridge":
        from sklearn.linear_model import Ridge

        return Ridge(alpha=1.0)
    from sklearn.ensemble import HistGradientBoostingRegressor

    return HistGradientBoostingRegressor(max_depth=3, max_iter=100, learning_rate=0.05, random_state=0)


def predictions(c: Ctx10, ps: list[Period10], moves: r10.Moves, tab: Table, kind: str) -> dict[int, dict[str, float]]:
    """Signal day index -> symbol -> prediction, each from a model fitted on the previous TRAIN periods only."""
    out: dict[int, dict[str, float]] = {}
    for k, p in enumerate(ps):
        past = [q for q in ps[max(0, k - TRAIN) : k] if q.month >= FIRST_TRAIN]
        if len(past) < TRAIN:
            continue
        xs, ys = [], []
        for q in past:
            held = moves.ret.get(q.month, {})
            syms = sorted(s for s in c.fut[q.signal] if s in held)
            if len(syms) < 10:
                continue
            xs.append(design(tab, q.month, syms))
            ys.append(ranks(held, syms))
        model = make_model(kind)
        model.fit(np.vstack(xs), np.concatenate(ys))
        syms = sorted(c.fut[p.signal])
        pred = model.predict(design(tab, p.month, syms))
        out[p.signal] = {s: float(v) for s, v in zip(syms, pred, strict=True)}
    return out


def make_idea(preds: dict[str, dict[int, dict[str, float]]]) -> Idea10:
    def learned(h: Here, sym: str, q: dict[str, Any]) -> float:
        return preds[str(q["model"])].get(h.t, {}).get(sym, math.nan)

    return Idea10(learned, grid(model=MODELS, n=(10, 20)), ("model",))


def main(stage: str) -> None:
    c = longfo.load_long()
    ps = r10.periods10(c)
    tab = table(c, ps)
    if stage == "features":
        print(len(tab), sorted(next(iter(tab.values()))))
        return
    moves = r10.stock_moves(c, ps)
    preds = {m: predictions(c, ps, moves, tab, m) for m in MODELS}
    idea = make_idea(preds)
    out = OUT88
    if stage == "check":
        res = futbook.run("check", out, "learned", idea, ALPHA88, c, FIT88, ps, moves)
        fit_ps = [p for p in ps if FIT88[0] <= p.month <= FIT88[1]]
        mid = fit_ps[len(fit_ps) // 2]
        n_univ = len(c.fut[mid.signal])
        cover = {n: len(v) / n_univ for n, v in tab[mid.month].items()}
        res["features"] = len(cover)
        res["feature_cover_median_period"] = cover
        res["passes_plan_check"] = bool(res["stocks_median"] >= 80 and min(cover.values()) >= 0.5)
        save(out / "data_check.json", res)
        print(json.dumps({k: v for k, v in res.items() if k != "feature_cover_median_period"}))
        print({k: round(v, 2) for k, v in cover.items()})
        return
    if not json.loads((out / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage == "test" and not json.loads((out / "frozen.json").read_text())["learned"]:
        print("nothing frozen")
        return
    res = futbook.run(stage, out, "learned", idea, ALPHA88, c, FIT88, ps, moves)
    rows = res.get("grid", [])
    print(json.dumps([{k: v for k, v in g.items() if k != "monthly"} for g in rows] or
                     {k: v for k, v in res.items() if k != "monthly"})[:3000])  # fmt: skip


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
