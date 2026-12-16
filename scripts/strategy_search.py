"""Search for a market-making strategy that makes money, with a held-out test.

    python scripts/strategy_search.py fit        # random search on 30 Jul 2019 only
    python scripts/strategy_search.py validate   # the fit-day winners on 30 Aug 2019
    git commit results/strategy/frozen.json      # freeze before looking at the test days
    python scripts/strategy_search.py test       # frozen rules, once, on the untouched days

The strategy is the event-driven queue-aware maker in cpp/src/queue_maker.cpp. On
the fit day every candidate is scored by its 10-second markout edge, not its P&L:

    edge = sum over fills of side * (mid 10 s later - fill price) * qty
           + rebate * volume - (taker fee + SEC + TAF)

P&L also contains the drift of whatever inventory is held, which a random search
would happily fit. The winner per stock and latency must have at least 100 fills on
the fit day. Scoring uses the top rebate tier, the most favourable assumption, to give
the strategy its best chance; results are reported for every tier.
"""

from __future__ import annotations

import argparse
import gzip
import itertools
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

import tickforge as tf
from tickforge import costs

H = 3_600_000_000_000
MIN = 60_000_000_000
START, END = 9 * H + 45 * MIN, 15 * H + 45 * MIN
SYMBOLS = ("AAPL", "MSFT", "INTC", "CSCO")
FIT, VALIDATE = "07302019", "08302019"
TEST = ("10302019", "12302019", "01302020", "01302019", "03272019")
LATENCIES_NS = (10_000, 100_000)
SCORE_TIER = "top"
MIN_FILLS = 100
N_CANDIDATES = 600
SPACE: dict[str, list[Any]] = {
    "levels": [1, 2, 3],
    "join_imb": [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 1.01],
    "keep_imb": [0.0, 0.1, 0.2, 0.3, 0.4],
    "max_join_queue": [0, 200, 500, 1000, 3000],
    "guard_ahead": [0, 200, 1000],
    "guard_behind": [0, 200, 500, 1000, 3000],
    "inv_skew": [0.0, 0.05],
}
BASELINE: dict[str, Any] = {k: v[0] for k, v in SPACE.items()}  # join and keep every touch
OUT = Path("results/strategy")


def candidates(seed: int = 0) -> list[dict[str, Any]]:
    keys = list(SPACE)
    grid = list(itertools.product(*SPACE.values()))
    rng = random.Random(seed)
    out = [BASELINE] + [dict(zip(keys, c, strict=True)) for c in rng.sample(grid, N_CANDIDATES)]
    # guard_ahead only matters together with guard_behind
    return [c for c in out if not (c["guard_behind"] == 0 and c["guard_ahead"] > 0)]


def run(ev: Any, date: str, params: dict[str, Any], latency_ns: int, marks: bool = False) -> dict[str, Any]:
    cfg = tf.QueueMakerConfig(
        start_ns=START,
        end_ns=END,
        latency_ns=latency_ns,
        maker_rebate=0.0,  # added per tier below: rebates do not change any decision
        taker_fee=costs.TAKER_FEE,
        sec_fee_rate=costs.sec_fee_rate(date),
        taf_per_share=costs.TAF_PER_SHARE,
        **params,
    )
    r = tf.run_queue_maker(ev, cfg)
    f = r.fills
    side = np.where(f["side"] == 0, 1.0, -1.0)
    px = f["price"] / 1e4
    q = f["qty"].astype(float)
    mo10 = float(np.nansum(side * (f["mid_10s"] - px) * q))
    mo1 = float(np.nansum(side * (f["mid_1s"] - px) * q))
    out: dict[str, Any] = {
        "fills": len(f),
        "volume": r.volume,
        "orders": r.orders,
        "cancels": r.cancels,
        "fees": r.fees,
        "final_inventory": r.final_inventory,
        "max_abs_inventory": int(np.abs(f["inventory_after"]).max()) if len(f) else 0,
        "markout_1s": mo1,
        "markout_10s": mo10,
        "pnl": {t: r.pnl + R * r.volume for t, R in costs.REBATE_TIERS.items()},
        "edge": {t: mo10 - r.fees + R * r.volume for t, R in costs.REBATE_TIERS.items()},
        "fill_sources": np.bincount(f["source"], minlength=4).tolist(),
    }
    if marks:
        m = r.marks
        out["path"] = {
            "minute": ((m["ts"] - START) / MIN).round(1).tolist(),
            "pnl_ex_rebate": (m["cash"] + m["inventory"] * m["mid"]).round(2).tolist(),
        }
    return out


def load(date: str, sym: str) -> Any:
    return tf.read_events(f"data/{date}_{sym}.tfev")


def stage_fit() -> None:
    cands = candidates()
    rows: list[dict[str, Any]] = []
    for sym in SYMBOLS:
        ev = load(FIT, sym)
        for lat in LATENCIES_NS:
            t = time.time()
            with ThreadPoolExecutor(4) as pool:
                res = list(pool.map(lambda c, lat=lat, ev=ev: run(ev, FIT, c, lat), cands))
            for c, r in zip(cands, res, strict=True):
                rows.append({"symbol": sym, "latency_ns": lat, "params": c, **r})
            print(f"{sym} {lat // 1000} us: {len(cands)} candidates in {time.time() - t:.0f} s", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "fit_grid.json.gz", "wt") as fh:
        json.dump(rows, fh)
    sel = {}
    for sym in SYMBOLS:
        for lat in LATENCIES_NS:
            g = [r for r in rows if r["symbol"] == sym and r["latency_ns"] == lat and r["fills"] >= MIN_FILLS]
            best = max(g, key=lambda r: r["edge"][SCORE_TIER])
            base = next(r for r in rows if r["symbol"] == sym and r["latency_ns"] == lat and r["params"] == BASELINE)
            share = float(np.mean([r["edge"][SCORE_TIER] > 0 for r in g]))
            sel[f"{sym}/{lat}"] = {
                "params": best["params"],
                "fit": best,
                "baseline_fit": base,
                "share_positive_edge": share,
                "candidates": len(g),
            }
            print(
                f"{sym} {lat // 1000:>3} us  best edge {best['edge'][SCORE_TIER]:8.1f}"
                f"  pnl {best['pnl'][SCORE_TIER]:8.1f}"
                f"  fills {best['fills']:5d}  share>0 {share:.2f}  {best['params']}"
            )
    (OUT / "selected.json").write_text(json.dumps(sel, indent=1))


def stage_validate() -> None:
    sel = json.loads((OUT / "selected.json").read_text())
    frozen: dict[str, Any] = {
        "score_tier": SCORE_TIER,
        "fit_day": FIT,
        "validation_day": VALIDATE,
        "test_days": list(TEST),
        "rules": {},
    }
    for key, s in sel.items():
        sym, lat = key.split("/")
        v = run(load(VALIDATE, sym), VALIDATE, s["params"], int(lat))
        passed = v["edge"][SCORE_TIER] > 0 and v["pnl"][SCORE_TIER] > 0
        frozen["rules"][key] = {"params": s["params"], "validation": v, "passed_validation": passed}
        print(
            f"{key:12s} validation edge {v['edge'][SCORE_TIER]:8.1f}  pnl {v['pnl'][SCORE_TIER]:8.1f}"
            f"  fills {v['fills']:5d}"
            f"  {'PASS' if passed else 'fail'}"
        )
    (OUT / "frozen.json").write_text(json.dumps(frozen, indent=1))


def stage_test() -> None:
    frozen = json.loads((OUT / "frozen.json").read_text())
    out: dict[str, Any] = {}
    for date in frozen["test_days"]:
        for sym in SYMBOLS:
            ev = load(date, sym)
            for key, rule in frozen["rules"].items():
                if not key.startswith(sym + "/"):
                    continue
                lat = int(key.split("/")[1])
                out[f"{date}/{key}"] = run(ev, date, rule["params"], lat, marks=True)
                out[f"{date}/{key}/baseline"] = run(ev, date, BASELINE, lat)
                r = out[f"{date}/{key}"]
                print(
                    f"{date} {key:12s} pnl {r['pnl'][SCORE_TIER]:8.1f}  edge {r['edge'][SCORE_TIER]:8.1f}"
                    f"  fills {r['fills']}",
                    flush=True,
                )
    (OUT / "test.json").write_text(json.dumps(out))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fit", "validate", "test"])
    a = ap.parse_args()
    {"fit": stage_fit, "validate": stage_validate, "test": stage_test}[a.stage]()


if __name__ == "__main__":
    main()
