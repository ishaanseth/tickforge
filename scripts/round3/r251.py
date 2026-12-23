"""Round 251: a weekly book of stock futures picked by a model trained on earlier years (docs/round251_plan.md),
idea 341.

Every fifth trading day, round 250's model (retrained each January on earlier years) ranks the shares of round 250's
universe that have a stock future; the top N futures are held long and the bottom N short from the next close for
five trading days, judged on the futures' own closes.

Usage: python r251.py futures | check | fit | gross | test
"""

from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import ohlc250
import pandas as pd
import r250
from pit import judge
from r3common import ROOT, save, summarise

OUT251 = ROOT / "results" / "round251"
FO = ROOT / "data" / "nsefo"
FUT251 = ROOT / "data" / "india" / "fut251.pkl"
N_TESTS251 = 341  # 340 tests to round 250, 1 idea here
ALPHA251 = 0.05 / N_TESTS251
FIT251 = (201607, 202012)
TEST251 = (202101, 202611)
STEP = 5
GRID = (10, 20)
CA_GAP = 0.05
TARGET_CLIP = 0.3

# today's stock futures charges (round 10's fees, STT at today's 0.02%) and round 10's slippage
STT, STAMP, NSE_TXN, SEBI, BROKERAGE, GST, SLIP = 0.0002, 0.00002, 0.0000183, 10 / 1e7, 20 / 1e6, 0.18, 0.0005


def round_trip(scale: float = 1.0) -> float:
    fees = (NSE_TXN + SEBI + BROKERAGE) * (1 + GST)
    return scale * (STT + STAMP + 2 * fees + 2 * SLIP)


# ------------------------------------------------------------------ futures


def parse_fut(path: Path) -> dict[str, list[tuple[int, float, float]]]:
    """symbol -> [(expiry yyyymmdd, close, contracts traded)] for stock futures in one F&O file."""
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode("utf-8", "replace")
    lines = text.splitlines()
    head = [h.strip() for h in lines[0].split(",")]
    ix = {h: i for i, h in enumerate(head)}
    out: dict[str, list[tuple[int, float, float]]] = {}
    new = "TckrSymb" in ix
    keep = [ln for ln in lines[1:] if (",STF," in ln if new else ln.startswith("FUTSTK"))]
    for r in csv.reader(io.StringIO("\n".join(keep))):
        try:
            if new:
                sym, exp = r[ix["TckrSymb"]], int(r[ix["XpryDt"]].replace("-", ""))
                c, v = float(r[ix["ClsPric"]] or 0), float(r[ix["TtlTradgVol"]] or 0)
            else:
                sym, exp = r[ix["SYMBOL"]], int(pd.Timestamp(r[ix["EXPIRY_DT"]]).strftime("%Y%m%d"))
                c, v = float(r[ix["CLOSE"]] or 0), float(r[ix["CONTRACTS"]] or 0)
        except (ValueError, IndexError):
            continue
        out.setdefault(sym, []).append((exp, c, v))
    return out


def futures() -> dict[int, dict[str, list[tuple[int, float, float]]]]:
    if FUT251.exists():
        cached: dict[int, dict[str, list[tuple[int, float, float]]]] = pd.read_pickle(FUT251)  # noqa: S301 (our own cache)
        return cached
    out = {int(f.stem): parse_fut(f) for f in sorted(FO.glob("*.zip"))}
    pd.to_pickle(out, FUT251)
    return out


def near(rows: list[tuple[int, float, float]], after: int) -> tuple[int, float, float] | None:
    """The nearest contract expiring after `after` with a close above zero."""
    c = [r for r in rows if r[0] > after and r[1] > 0]
    return min(c) if c else None


def futures_returns(dates: np.ndarray, syms: np.ndarray, share_ret: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(T x S daily futures return over (k-1, k], NaN where none; T x S has a traded near-month future on day k)."""
    fu = futures()
    col = {str(s): j for j, s in enumerate(syms)}
    ret = np.full((len(dates), len(syms)), np.nan)
    traded = np.zeros((len(dates), len(syms)), dtype=bool)
    prev_day: int | None = None
    for k, d in enumerate(dates.tolist()):
        today = fu.get(d)
        if today is None:
            continue
        for sym, rows in today.items():
            j = col.get(sym)
            if j is None:
                continue
            nr = near(rows, d - 1)
            if nr is not None and nr[2] > 0 and nr[0] >= d:
                traded[k, j] = True
            if prev_day is None or prev_day not in fu or sym not in fu[prev_day]:
                continue
            held = near(fu[prev_day][sym], prev_day)  # rolled at the previous close if it was an expiry day
            if held is None:
                continue
            now = next((r for r in rows if r[0] == held[0] and r[1] > 0), None)
            if now is None:
                continue
            r = now[1] / held[1] - 1.0
            cr = share_ret[k, j]
            if np.isfinite(cr) and abs(r - cr) > CA_GAP:
                r = cr
            ret[k, j] = r
        prev_day = d
    return ret, traded


# ------------------------------------------------------------------ data


def share_returns() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(dates, symbols, T x S split-adjusted simple daily returns; moves beyond ±40% in log terms missing)."""
    z = ohlc250.load()
    p = r250.adjusted_prev(z)
    c = z["close"].astype(np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.log(c / p)
    lr = np.where(np.abs(lr) > r250.MAX_LOG_MOVE, np.nan, lr)
    return z["dates"], z["symbols"], np.expm1(lr)


def build() -> dict[str, Any]:
    dates, syms, sret = share_returns()
    fret, traded = futures_returns(dates, syms, sret)
    tab = r250.load_table()
    di = {int(d): i for i, d in enumerate(dates)}
    idx = np.array([di[int(d)] for d in tab["day"]])
    sig = idx % STEP == 0
    rows = {k: v[sig] for k, v in tab.items()}
    rows["idx"] = idx[sig]
    lr = np.log1p(np.nan_to_num(sret))
    cum = np.vstack([np.zeros((1, lr.shape[1])), np.cumsum(lr, axis=0)])  # cum[k] = sum of days < k
    i, j = rows["idx"], rows["sym"]
    ok = i + STEP + 1 < len(dates)
    y = np.full(len(i), np.nan)
    y[ok] = cum[i[ok] + STEP + 2, j[ok]] - cum[i[ok] + 2, j[ok]]  # days t+2 .. t+6
    rows["y"] = y
    rows["end_day"] = np.where(ok, dates[np.minimum(i + STEP + 1, len(dates) - 1)], 0)
    rows["has_fut"] = traded[i, j]
    return {"dates": dates, "fret": fret, "rows": rows}


def walk_forward(rows: dict[str, np.ndarray], years: list[int]) -> np.ndarray:
    pred = np.full(len(rows["y"]), np.nan)
    s = pd.Series(np.clip(rows["y"], -TARGET_CLIP, TARGET_CLIP))
    ydm = (s - s.groupby(rows["day"]).transform("mean")).to_numpy()
    for yr in years:
        tr = (rows["end_day"] > 0) & (rows["end_day"] < yr * 10000) & np.isfinite(ydm)
        te = rows["day"] // 10000 == yr
        if not te.any():
            continue
        pred[te] = r250.fit_predict(rows["X"][tr], ydm[tr], rows["X"][te], rows["day"][te])
        print("year", yr, "train", int(tr.sum()), "predict", int(te.sum()), flush=True)
    return pred


def book(data: dict[str, Any], pred: np.ndarray, n: int, scale: float = 1.0,
         gross: bool = False) -> tuple[np.ndarray, np.ndarray, dict[str, float]]:  # fmt: skip
    """(days, daily return per rupee of the long side, counts) of the weekly futures book."""
    rows, fret, dates = data["rows"], data["fret"], data["dates"]
    cost = 0.0 if gross else round_trip(scale) / 2.0  # per position opened or closed
    ok = np.isfinite(pred) & rows["has_fut"]
    df = pd.DataFrame({"i": rows["idx"][ok], "j": rows["sym"][ok], "p": pred[ok]})
    held_l: set[int] = set()
    held_s: set[int] = set()
    out: dict[int, float] = {}
    counts = {"weeks": 0, "position_days": 0, "missing_days": 0}
    for i, g in df.groupby("i", sort=True):
        if len(g) < 2 * n or i + STEP + 1 >= len(dates):
            continue
        g = g.sort_values("p", ascending=False, kind="stable")
        new_l, new_s = set(g["j"].iloc[:n].tolist()), set(g["j"].iloc[-n:].tolist())
        changes = len(new_l ^ held_l) + len(new_s ^ held_s)
        held_l, held_s = new_l, new_s
        counts["weeks"] += 1
        first = i + 2
        out[int(dates[first])] = out.get(int(dates[first]), 0.0) - changes * cost / n
        for k in range(first, i + STEP + 2):
            rl = fret[k, list(held_l)]
            rs = fret[k, list(held_s)]
            counts["position_days"] += 2 * n
            counts["missing_days"] += int((~np.isfinite(rl)).sum() + (~np.isfinite(rs)).sum())
            out[int(dates[k])] = out.get(int(dates[k]), 0.0) + (np.nansum(rl) - np.nansum(rs)) / n
    d = np.array(sorted(out))
    return d, np.array([out[x] for x in d]), {k: float(v) for k, v in counts.items()}


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def nifty_daily(dates: np.ndarray) -> np.ndarray:
    """Nifty's daily simple return on the share calendar, from round 8's panel (its nifty_rc), for the beta only."""
    import r8

    pn = np.load(r8.DATA8 / "panel.npz", allow_pickle=True)
    m = dict(zip(pn["dates"].tolist(), pn["nifty_rc"].tolist(), strict=True))
    return np.array([m.get(int(d), np.nan) for d in dates])


def main(stage: str) -> None:
    OUT251.mkdir(parents=True, exist_ok=True)
    if stage == "futures":
        futures()
        return
    data = build()
    rows = data["rows"]
    fit_sig = (rows["day"] // 100 >= FIT251[0]) & (rows["day"] // 100 <= FIT251[1])
    if stage == "check":
        per = pd.Series(rows["has_fut"][fit_sig]).groupby(rows["day"][fit_sig]).sum()
        res: dict[str, Any] = {str(n): float((per >= 4 * n).mean()) for n in GRID}
        res.update({"signal_days": len(per), "median_with_future": float(per.median()),
                    "ok": {str(n): float((per >= 4 * n).mean()) >= 0.9 for n in GRID}})  # fmt: skip
        save(OUT251 / "data_check.json", res)
        print(json.dumps(res, indent=1))
        return
    chk = json.loads((OUT251 / "data_check.json").read_text())["ok"]
    grid = [n for n in GRID if chk[str(n)]]
    cache = ROOT / "data" / "india" / "pred251_{}.npy"
    if stage in ("fit", "gross"):
        path = Path(str(cache).format("fit"))
        if path.exists():
            pred = np.load(path)
        else:
            pred = walk_forward(rows, list(range(2016, 2021)))
            np.save(path, pred)
        grid_res: list[dict[str, Any]] = []
        mkt = nifty_daily(data["dates"])
        md = dict(zip(data["dates"].tolist(), mkt.tolist(), strict=True))
        for n in grid:
            d, r, cnt = book(data, pred, n, gross=stage == "gross")
            sel = (d // 100 >= FIT251[0]) & (d // 100 <= FIT251[1])
            m, x = r250.monthly(d, r, *FIT251)
            s = summarise(m, x)
            mk = np.array([md.get(int(v), np.nan) for v in d[sel]])
            okm = np.isfinite(mk)
            beta = float(np.cov(r[sel][okm], mk[okm])[0, 1] / np.var(mk[okm], ddof=1))
            grid_res.append({"n": n, **s, "beta_daily": beta, **cnt, "qualifies": qualifies(s)})
            print(stage, n, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                  "beta", round(beta, 2), flush=True)  # fmt: skip
        if stage == "gross":
            save(OUT251 / "gross.json", [{"n": q["n"], "ann_return_before_costs": q["ann_return"],
                                          "t_nw": q["t_nw"]} for q in grid_res])  # fmt: skip
            return
        best = max((q for q in grid_res if q["qualifies"]), key=lambda q: q["sharpe"], default=None)
        save(OUT251 / "fit.json", {"grid": grid_res})
        save(OUT251 / "frozen.json", {"n": None if best is None else best["n"]})
        print("frozen", None if best is None else best["n"])
    elif stage == "test":
        n = json.loads((OUT251 / "frozen.json").read_text())["n"]
        if n is None:
            raise SystemExit("nothing frozen")
        path = Path(str(cache).format("test"))
        pred = np.load(path) if path.exists() else walk_forward(rows, list(range(2021, 2027)))
        np.save(path, pred)
        d, r, _ = book(data, pred, n)
        m, x = r250.monthly(d, r, *TEST251)
        d15, r15, _ = book(data, pred, n, 1.5)
        _, x15 = r250.monthly(d15, r15, *TEST251)
        v = judge(m, x, x15, ALPHA251)
        save(OUT251 / "test.json", {"n": n, **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
