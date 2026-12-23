"""Paper record for round 250's frozen book (docs/round250_plan.md; results/round250/).

Round 250 passed rule 4 on 2021 to November 2026, but its checks found the gain sits in selling shares without
futures at NSE's printed opening price. This keeps its forward record from January 2027, with no money in, on the
share files paper62.py downloads (from November 2025, for the year of history the measures need).

Each evening it rebuilds round 250's 24 measures for the day's 200 most traded shares, scores them with the model
trained once on every target day to 16 December 2026 (the last day of the research files; the plan's January 2027
refit, kept in paper/round250/model/), and writes the next session's 10 buys and 10 sales to orders/YYYYMMDD.json
before the market opens. When the next day's file arrives it books those orders at that day's open and close, with
the plan's costs.

Two differences from the research code, as in paper62.py: NSE's previous close is used without round 8's Yahoo split
events (moves beyond ±40% in log terms still count as missing), and the model is the one trained here, not retrained.
The record checks whether the pattern lasts on months nobody has seen. It cannot check whether the opening-auction
price can really be had: only small real trades can.

Usage: python paper250.py train | update | daily | compare
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import ohlc250
import pandas as pd
import paper62
from r3common import ROOT, save, summarise

OUT_P = ROOT / "paper" / "round250"
MODEL_DIR = OUT_P / "model"
TEST = ROOT / "results" / "round250" / "test.json"
FROM = 20251101
PAPER_START = 202701
ORDERS_FROM = 20261231
N = 10
UNIVERSE = 200
MAX_LOG_MOVE = 0.4
FEATURES = (
    "sr1", "sr5", "sr21", "sr63", "on1", "on5", "on21", "on63", "dr1", "dr5", "dr21", "mom",
    "vol21", "max21", "rng1", "rng21", "clv1", "clv5", "vshock", "tshock", "size", "amihud", "lnc", "hi252",
)  # fmt: skip
EXCH, SEBI, STAMP, BROKER, GST, STT, SLIP = 0.0000297, 0.000001, 0.00003, 0.0001, 0.18, 0.00025, 0.0002


def round_trip(scale: float = 1.0) -> float:
    fees = EXCH + SEBI + BROKER
    return scale * (2 * fees + STAMP + STT + 2 * GST * fees + 2 * SLIP)


# ------------------------------------------------------------------ panel and measures (round 250's, unchanged)


def panel(cm_dir: Path) -> dict[str, np.ndarray]:
    files = sorted(cm_dir.glob("*.zip"))
    per = [ohlc250.parse(f) for f in files]
    syms = sorted({s for d in per for s in d})
    col = {s: i for i, s in enumerate(syms)}
    arr = np.full((len(ohlc250.FIELDS), len(files), len(syms)), np.nan)
    for t, d in enumerate(per):
        for s, v in d.items():
            arr[:, t, col[s]] = v
    out = {f: arr[i] for i, f in enumerate(ohlc250.FIELDS)}
    out["dates"] = np.array([int(f.stem) for f in files])
    out["symbols"] = np.array(syms)
    return out


def rank_row(x: np.ndarray, m: np.ndarray) -> np.ndarray:
    out = np.zeros(len(x))
    ok = m & np.isfinite(x)
    k = int(ok.sum())
    if k >= 2:
        r = pd.Series(x[ok]).rank(method="average").to_numpy()
        out[ok] = (r - 1.0) / (k - 1.0) - 0.5
    return out


def measures(z: dict[str, np.ndarray], prev: np.ndarray | None = None) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """(universe mask, measure -> raw values), each T x S, as in r250.build_table."""
    keys = ("open", "high", "low", "close", "value", "trades")
    o, h, low, c, v, n = (np.asarray(z[k], dtype=np.float64) for k in keys)
    p = np.asarray(z["prev"], dtype=np.float64) if prev is None else prev
    with np.errstate(divide="ignore", invalid="ignore"):
        sr = c / o - 1.0
        on = np.log(o / p)
        dr = np.log(c / p)
        bad = (np.abs(on) > MAX_LOG_MOVE) | (np.abs(dr) > MAX_LOG_MOVE) | ~(o > 0) | ~(c > 0)
        on = np.where(bad, np.nan, np.expm1(on))
        dr = np.where(bad, np.nan, dr)
        sr = np.where(~(o > 0) | ~(c > 0) | (np.abs(np.log(c / o)) > MAX_LOG_MOVE), np.nan, sr)
        rng = np.where((h > 0) & (low > 0), np.log(h / low), np.nan)
        clv = np.where(h > low, (c - low) / (h - low), 0.5)
        clv = np.where(np.isfinite(c), clv, np.nan)
        cnt = pd.DataFrame(c).notna().rolling(60, min_periods=1).sum().to_numpy()
        med = pd.DataFrame(v).rolling(60, min_periods=55).median().to_numpy()
        ok = (cnt >= 55) & (c >= 20.0) & np.isfinite(med)
        mask = np.zeros_like(ok)
        score = np.where(ok, med, -np.inf)
        for t in range(len(c)):
            k = int(ok[t].sum())
            if k:
                mask[t, np.argpartition(-score[t], min(UNIVERSE, k) - 1)[: min(UNIVERSE, k)]] = True

        def roll(x: np.ndarray, w: int, how: str = "mean") -> np.ndarray:
            rolled = getattr(pd.DataFrame(x).rolling(w, min_periods=max(1, int(w * 0.8))), how)()
            return np.asarray(rolled.to_numpy(), dtype=np.float64)

        medn = pd.DataFrame(n).rolling(60, min_periods=30).median().to_numpy()
        raw = {
            "sr1": sr, "sr5": roll(sr, 5), "sr21": roll(sr, 21), "sr63": roll(sr, 63),
            "on1": on, "on5": roll(on, 5), "on21": roll(on, 21), "on63": roll(on, 63),
            "dr1": dr, "dr5": roll(dr, 5, "sum"), "dr21": roll(dr, 21, "sum"),
            "mom": pd.DataFrame(roll(dr, 231, "sum")).shift(21).to_numpy(),
            "vol21": roll(dr, 21, "std"), "max21": roll(dr, 21, "max"),
            "rng1": rng, "rng21": roll(rng, 21), "clv1": clv, "clv5": roll(clv, 5),
            "vshock": np.log(v / med), "tshock": np.log(n / medn), "size": np.log(med),
            "amihud": roll(np.abs(dr) / (v / 1e7), 21), "lnc": np.log(c),
            "hi252": np.log(c / pd.DataFrame(c).rolling(252, min_periods=200).max().to_numpy()),
        }  # fmt: skip
    raw["_session"] = sr
    return mask, raw


def day_rows(mask: np.ndarray, raw: dict[str, np.ndarray], t: int) -> tuple[np.ndarray, np.ndarray]:
    """(columns of day t's universe, their ranked measures)."""
    cols = np.nonzero(mask[t])[0]
    x = np.column_stack([rank_row(raw[f][t], mask[t])[cols] for f in FEATURES])
    return cols, x


# ------------------------------------------------------------------ the frozen model


def train() -> None:
    """Fit the plan's model once on every research row whose target day is before January 2027."""
    import lightgbm as lgb
    import r250

    tab = r250.load_table()
    ok = np.isfinite(tab["y"]) & (tab["target_day"] < 20270101) & (tab["target_day"] > 0)
    s = pd.Series(np.where(ok, np.clip(tab["y"], -r250.TARGET_CLIP, r250.TARGET_CLIP), np.nan))
    y = (s - s.groupby(tab["day"]).transform("mean")).to_numpy()[ok]
    x = tab["X"][ok]
    a = np.c_[np.ones(len(x)), x]
    reg = np.eye(a.shape[1])
    reg[0, 0] = 0.0
    beta = np.linalg.solve(a.T @ a + reg, a.T @ y)
    m = lgb.LGBMRegressor(n_estimators=300, num_leaves=31, learning_rate=0.05, min_child_samples=500,
                          subsample=0.5, subsample_freq=1, colsample_bytree=0.8, random_state=250,
                          n_jobs=4, verbose=-1)  # fmt: skip
    m.fit(x, y)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    last = int(tab["target_day"][ok].max())
    meta = {
        "features": list(FEATURES),
        "beta": [float(b) for b in beta],
        "rows": int(ok.sum()),
        "last_target_day": last,
    }
    save(MODEL_DIR / "ridge.json", meta)
    m.booster_.save_model(str(MODEL_DIR / "lightgbm.txt"))
    print("trained on", int(ok.sum()), "rows to", int(tab["target_day"][ok].max()))


def score(x: np.ndarray) -> np.ndarray:
    import lightgbm as lgb

    beta = np.array(json.loads((MODEL_DIR / "ridge.json").read_text())["beta"])
    p1 = np.c_[np.ones(len(x)), x] @ beta
    p2 = lgb.Booster(model_file=str(MODEL_DIR / "lightgbm.txt")).predict(x)

    def z(a: np.ndarray) -> np.ndarray:
        sd = a.std(ddof=1)
        return (a - a.mean()) / sd if sd > 0 else np.zeros_like(a)

    out: np.ndarray = np.add(0.5 * z(np.asarray(p1)), 0.5 * z(np.asarray(p2)))
    return out


# ------------------------------------------------------------------ the record


def update(data_dir: Path = paper62.DATA_P, out_dir: Path = OUT_P, orders_from: int = ORDERS_FROM,
           first_month: int = PAPER_START) -> dict[str, Any]:  # fmt: skip
    z = panel(data_dir / "cm")
    mask, raw = measures(z)
    dates, syms = z["dates"], z["symbols"]
    (out_dir / "orders").mkdir(parents=True, exist_ok=True)
    rows = []
    for t, d in enumerate(dates):
        if d < orders_from:
            continue
        cols, x = day_rows(mask, raw, t)
        if len(cols) < 2 * N:
            continue
        order = np.argsort(-score(x), kind="stable")
        buys, sells = [str(s) for s in syms[cols[order[:N]]]], [str(s) for s in syms[cols[order[-N:]]]]
        path = out_dir / "orders" / f"{d}.json"
        if not path.exists():  # an order is written once and never changed
            save(path, {"signal_day": int(d), "trade": "the next session: buy or sell at the open, close at the close",
                        "buy": buys, "sell": sells})  # fmt: skip
        if t + 1 < len(dates):
            o = json.loads(path.read_text())
            nxt = raw["_session"][t + 1]
            col = {str(s): j for j, s in enumerate(syms)}
            rt = round_trip()
            lo = [nxt[col[s]] - rt for s in o["buy"] if np.isfinite(nxt[col[s]])]
            sh = [-nxt[col[s]] - rt for s in o["sell"] if np.isfinite(nxt[col[s]])]
            rows.append({"day": int(dates[t + 1]), "long": sum(lo) / N, "short": sum(sh) / N,
                         "book": (sum(lo) + sum(sh)) / N})  # fmt: skip
    with open(out_dir / "ledger.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "long_side", "short_side", "book_after_costs"])
        for r in rows:
            w.writerow([r["day"], f"{r['long']:.6f}", f"{r['short']:.6f}", f"{r['book']:.6f}"])
    counted = [r for r in rows if r["day"] // 100 >= first_month]
    months = sorted({r["day"] // 100 for r in counted})
    finished = [m for m in months if any(d // 100 > m for d in dates)]
    mret = np.array([sum(r["book"] for r in counted if r["day"] // 100 == m) for m in finished])
    summ: dict[str, Any] = {"as_of": int(dates[-1]), "first_month": first_month, "days": len(counted),
                            "months": len(finished)}  # fmt: skip
    if len(finished) >= 2:
        s = summarise(np.array(finished), mret)
        summ.update({k: s[k] for k in ("ann_return", "sharpe", "t_nw", "p_one_sided", "years_up", "years")})
    save(out_dir / "summary.json", summ)
    test = json.loads(TEST.read_text())
    lines = [
        "# Round 250 paper record: shares held only during the session",
        "",
        "Written by `scripts/round3/paper250.py`; do not edit by hand. No money is traded. Each evening the frozen "
        "model ranks the day's 200 most traded shares; the 10 highest are to be bought and the 10 lowest sold at the "
        "next open, both closed at that day's close, with the plan's intraday costs. On 2021 to November 2026 the "
        f"book made {test['ann_return'] * 100:.1f}% a year after costs (Newey-West t {test['t_nw']:.2f}), which "
        "passed rule 4, but the gain sat in selling shares without futures at NSE's printed opening price, and at "
        "twice the costs it made 4.6% a year. This record checks whether the pattern lasts; it cannot check "
        "whether the opening price can really be had.",
        "",
        f"Data through {summ['as_of']}. Days booked from January 2027: {summ['days']}. Months finished: "
        f"{summ['months']}.",
        "",
    ]
    if "ann_return" in summ:
        lines.append(f"So far: {summ['ann_return'] * 100:.1f}% a year after costs, Sharpe {summ['sharpe']:.2f}, "
                     f"Newey-West t {summ['t_nw']:.2f}.")  # fmt: skip
    else:
        lines.append("Too few finished months to judge yet.")
    lines += ["", "Each evening's orders are in [`orders/`](orders/); the booked days are in "
              "[`ledger.csv`](ledger.csv)."]  # fmt: skip
    (out_dir / "README.md").write_text("\n".join(lines) + "\n")
    return summ


def compare() -> dict[str, Any]:
    """Score January to November 2026 with the frozen model twice, from this script's measures (built from 2024's
    files on) and from the research table, and count how many of the 20 daily picks agree."""
    import r250

    z = ohlc250.load()
    sel = z["dates"] >= 20240101
    zz = {k: z[k][sel] for k in z if k not in ("symbols", "dates")}
    zz["symbols"], zz["dates"] = z["symbols"], z["dates"][sel]
    mask, raw = measures(zz)
    tab = r250.load_table()
    same = total = 0
    for t, d in enumerate(zz["dates"]):
        if not 20260101 <= d <= 20261130:
            continue
        cols, x = day_rows(mask, raw, t)
        o = np.argsort(-score(x), kind="stable")
        a = {("b", int(j)) for j in cols[o[:N]]} | {("s", int(j)) for j in cols[o[-N:]]}
        r = tab["day"] == d
        o2 = np.argsort(-score(tab["X"][r]), kind="stable")
        b = {("b", int(j)) for j in tab["sym"][r][o2[:N]]} | {("s", int(j)) for j in tab["sym"][r][o2[-N:]]}
        same += len(a & b)
        total += 2 * N
    out = {"what": "picks from paper250.py's measures against the research table's, same frozen model, "
           "January to November 2026", "pick_overlap": same / total}  # fmt: skip
    save(OUT_P / "compare.json", out)
    print(out)
    return out


def main(stage: str) -> None:
    if stage == "train":
        train()
    elif stage == "update":
        print(update())
    elif stage == "daily":
        print(paper62.fetch(first=FROM))
        print(update())
    elif stage == "compare":
        compare()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
