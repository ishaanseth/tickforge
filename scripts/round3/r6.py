"""Round 6 (see docs/round6_plan.md): Indian sector and size indices, hedged with Nifty futures.

Each rule holds cash baskets that track NSE indices and shorts Nifty futures for the same amount.
Signals use closes up to day t, the trade is made at the close of day t + 1 and the new holding
earns from day t + 2. Usage: python r6.py download | fit | freeze | test
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, excess_over_market, monthly, qualifies, save, summarise
from r5common import CHART_URL, LAST_DAY5, Mkt, align, build, market, parse_ohlc, side_costs, week_ends

DATA6 = ROOT / "data" / "india6"
OUT6 = ROOT / "results" / "round6"
SECTORS = ("it", "bank", "auto", "fmcg", "pharma", "metal", "realty", "energy", "psubank", "media")
TICKERS6 = {
    "it": "^CNXIT",
    "bank": "^NSEBANK",
    "auto": "^CNXAUTO",
    "fmcg": "^CNXFMCG",
    "pharma": "^CNXPHARMA",
    "metal": "^CNXMETAL",
    "realty": "^CNXREALTY",
    "energy": "^CNXENERGY",
    "psubank": "^CNXPSUBANK",
    "media": "^CNXMEDIA",
    "mid50": "^NSEMDCP50",
    "next50": "^NSMIDCP",
    "usdinr": "INR=X",
}

FIT6 = (20110805, 20181231)
PRE6 = (20070924, 20110804)
TEST_START6 = 20190101
LAST_DAY6 = LAST_DAY5
N_TESTS6 = 41  # 33 tests in rounds 1 to 5, 8 ideas here
ALPHA6 = 0.05 / N_TESTS6
MAX_FILL = 5
MAX_DAY_MOVE = 0.20

# Per rupee traded: Zerodha's equity delivery charges, December 2026.
STT_CASH = 0.001
STAMP_CASH = 0.00015
NSE_CASH = 0.0000297
SEBI = 10 / 1e7
GST = 0.18
SLIP6 = {"mid50": 0.0010}
SLIP6_DEFAULT = 0.0005


def cash_costs(name: str, scale: float = 1.0) -> tuple[float, float]:
    """(cost per rupee bought, cost per rupee sold) for a cash basket tracking `name`."""
    fees = (NSE_CASH + SEBI) * (1 + GST)
    slip = SLIP6.get(name, SLIP6_DEFAULT)
    return scale * (STT_CASH + STAMP_CASH + fees + slip), scale * (STT_CASH + fees + slip)


# ------------------------------------------------------------------ data


def fill_forward(x: np.ndarray, limit: int = MAX_FILL) -> np.ndarray:
    """Carry each finite value forward over at most `limit` missing days."""
    out = x.copy()
    gap = 0
    for t in range(1, len(out)):
        if np.isfinite(x[t]):
            gap = 0
        elif np.isfinite(out[t - 1]) and gap < limit:
            out[t] = out[t - 1]
            gap += 1
        else:
            gap = limit
    return out


def day_returns(close: np.ndarray) -> np.ndarray:
    """Close to close; NaN where either close is missing, 0 where the move is a data error."""
    r = np.r_[np.nan, close[1:] / close[:-1] - 1.0]
    r[np.isfinite(r) & (np.abs(r) > MAX_DAY_MOVE)] = 0.0
    out: np.ndarray = r
    return out


def earlier(dates: np.ndarray, d: np.ndarray, v: np.ndarray) -> np.ndarray:
    """For each day, v on the last date in d strictly before it."""
    last = np.searchsorted(d, dates, side="left") - 1
    out = np.full(len(dates), np.nan)
    ok = last >= 0
    out[ok] = v[last[ok]]
    return out


@dataclass
class Panel:
    nifty: Mkt
    close: dict[str, np.ndarray]  # aligned to nifty.dates, carried forward at most MAX_FILL days
    ret: dict[str, np.ndarray]
    usd: np.ndarray  # dollar-rupee close of the last date strictly before each day
    cost_scale: float = 1.0
    nifty_ret: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        self.nifty_ret = day_returns(self.nifty.close)

    @property
    def dates(self) -> np.ndarray:
        return self.nifty.dates


def make_panel(nifty: Mkt, raw: dict[str, tuple[np.ndarray, np.ndarray]], usd: tuple[np.ndarray, np.ndarray]) -> Panel:
    close = {k: fill_forward(align(nifty.dates, d, c)) for k, (d, c) in raw.items()}
    return Panel(nifty, close, {k: day_returns(c) for k, c in close.items()}, earlier(nifty.dates, *usd))


def read6(name: str, data_dir: Path = DATA6) -> tuple[np.ndarray, np.ndarray]:
    path = data_dir / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"missing {path}: run `make data-india6`")
    d, _, c = parse_ohlc(json.loads(path.read_text()))
    keep = d <= LAST_DAY6
    return d[keep], c[keep]


def load(data_dir: Path = DATA6) -> Panel:
    raw = {k: read6(k, data_dir) for k in TICKERS6 if k != "usdinr"}
    return make_panel(build("nifty"), raw, read6("usdinr", data_dir))


def md5s6(data_dir: Path = DATA6) -> dict[str, str]:
    return {f"{n}.json": hashlib.md5((data_dir / f"{n}.json").read_bytes()).hexdigest() for n in TICKERS6}  # noqa: S324


# ------------------------------------------------------------------ trading

Weights = dict[str, np.ndarray]  # chosen at each close; NaN before the rule has a full signal


def book6(p: Panel, w: Weights) -> np.ndarray:
    """Daily net return of the hedged holdings: baskets bought at close t + 1, earning from t + 2."""
    n = len(p.dates)
    names = list(w)
    hold = {k: np.r_[np.nan, np.nan, v[:-2]] for k, v in w.items()}
    started = np.all([np.isfinite(hold[k]) for k in names], axis=0) if names else np.zeros(n, bool)
    h = {k: np.where(started, np.nan_to_num(hold[k]), 0.0) for k in names}
    hedge = np.sum([h[k] for k in names], axis=0) if names else np.zeros(n)
    gross = np.zeros(n)
    for k in names:
        gross += h[k] * np.nan_to_num(p.ret[k])
    gross -= hedge * np.nan_to_num(p.nifty_ret)

    def nxt(x: np.ndarray) -> np.ndarray:
        out: np.ndarray = np.r_[x[1:], x[-1]]
        return out

    cost = np.zeros(n)  # charged on the day of the trade, at its close
    for k in names:
        buy, sell = cash_costs(k, p.cost_scale)
        d = nxt(h[k]) - h[k]
        cost += buy * np.maximum(d, 0.0) + sell * np.maximum(-d, 0.0)
    fbuy, fsell = side_costs("nifty", p.cost_scale)
    dh = nxt(hedge) - hedge  # a larger hedge is a larger short: a futures sale
    cost += fsell * np.maximum(dh, 0.0) + fbuy * np.maximum(-dh, 0.0)
    exp = p.nifty.expiry[p.nifty.expiry < n - 1]
    cost[exp] += (fbuy + fsell) * np.minimum(hedge[exp], hedge[exp + 1])
    out: np.ndarray = gross - cost
    first = np.flatnonzero(started)
    if len(first) and first[0] > 0:
        out[first[0]] += -cost[first[0] - 1]  # the entry trade is charged on the first day held
    out[~started] = np.nan
    return out


def month_ends(dates: np.ndarray) -> np.ndarray:
    m = dates // 100
    out: np.ndarray = np.flatnonzero(np.r_[m[1:] != m[:-1], True])
    return out


Pick = dict[str, float]


def hold_choice(n: int, rebal: np.ndarray, picks: list[Pick | None], names: list[str]) -> Weights:
    """Weights chosen at each rebalance close, kept until the next; NaN before the first full signal."""
    w = {k: np.full(n, np.nan) for k in names}
    for i, (t, pick) in enumerate(zip(rebal, picks, strict=True)):
        if pick is None:
            continue
        end = rebal[i + 1] if i + 1 < len(rebal) else n
        for k in names:
            w[k][t:end] = pick.get(k, 0.0)
    return w


def pick_top(score: dict[str, float], k: int, low: bool = False) -> Pick | None:
    """Equal weights in the k best (or lowest) scores, or None unless every sector has a score."""
    if len(score) < len(SECTORS) or not all(np.isfinite(v) for v in score.values()):
        return None
    order = sorted(score, key=lambda s: (score[s], s), reverse=not low)
    return {s: 1.0 / k for s in order[:k]}


def sector_rule(
    p: Panel, rebal: np.ndarray, scorer: Callable[[int, int], dict[str, float]], k: int, low: bool
) -> Weights:
    picks = [pick_top(scorer(i, int(t)), k, low) for i, t in enumerate(rebal)]
    return hold_choice(len(p.dates), rebal, picks, list(SECTORS))


def past_return(c: np.ndarray, t: int, s: int) -> float:
    if s < 0 or not (np.isfinite(c[t]) and np.isfinite(c[s])):
        return np.nan
    return float(c[t] / c[s] - 1.0)


# ------------------------------------------------------------------ the eight ideas


def sector_momentum(p: Panel, q: Point) -> Weights:
    me = month_ends(p.dates)
    L = int(q["L"])

    def score(i: int, t: int) -> dict[str, float]:
        s = int(me[i - L]) if i >= L else -1
        return {k: past_return(p.close[k], t, s) for k in SECTORS}

    return sector_rule(p, me, score, int(q["k"]), low=False)


def sector_reversal(p: Panel, q: Point) -> Weights:
    we, n = week_ends(p.dates), int(q["n"])
    return sector_rule(p, we, lambda _i, t: {k: past_return(p.close[k], t, t - n) for k in SECTORS}, int(q["k"]), True)


def low_vol(p: Panel, q: Point) -> Weights:
    me, n = month_ends(p.dates), int(q["n"])

    def score(_i: int, t: int) -> dict[str, float]:
        out = {}
        for k in SECTORS:
            r = p.ret[k][max(t - n + 1, 0) : t + 1]
            ok = r[np.isfinite(r)]
            out[k] = float(np.std(ok, ddof=1)) if t - n + 1 >= 0 and len(ok) >= 0.9 * n else np.nan
        return out

    return sector_rule(p, me, score, int(q["k"]), low=True)


def seasonality(p: Panel, q: Point) -> Weights:
    me = month_ends(p.dates)
    months = p.dates[me] // 100

    def score(i: int, _t: int) -> dict[str, float]:
        coming = (int(months[i]) % 100) % 12 + 1
        out = {}
        for k in SECTORS:
            c = p.close[k]
            past = [
                past_return(c, int(me[j]), int(me[j - 1])) for j in range(1, i + 1) if int(months[j]) % 100 == coming
            ]
            vals = [v for v in past if np.isfinite(v)]
            out[k] = float(np.mean(vals)) if len(vals) >= 3 else np.nan
        return out

    return sector_rule(p, me, score, int(q["k"]), low=False)


def near_high(p: Panel, q: Point) -> Weights:
    me = month_ends(p.dates)

    def score(_i: int, t: int) -> dict[str, float]:
        out = {}
        for k in SECTORS:
            c = p.close[k][max(t - 249, 0) : t + 1]
            ok = t >= 249 and np.isfinite(c[0]) and np.isfinite(c[-1])
            out[k] = float(c[-1] / np.nanmax(c)) if ok else np.nan
        return out

    return sector_rule(p, me, score, int(q["k"]), low=False)


def midcaps(p: Panel, q: Point) -> Weights:
    me, a, mode = month_ends(p.dates), str(q["index"]), q["mode"]
    picks: list[Pick | None] = []
    for i, t in enumerate(me):
        if mode == "always":
            ok = np.isfinite(p.close[a][t])
            picks.append({a: 1.0} if ok else None)
            continue
        L = int(mode)
        s = int(me[i - L]) if i >= L else -1
        rel = past_return(p.close[a], int(t), s) - past_return(p.nifty.close, int(t), s)
        picks.append(None if not np.isfinite(rel) else {a: 1.0 if rel > 0 else 0.0})
    return hold_choice(len(p.dates), me, picks, [a])


def rupee_it(p: Panel, q: Point) -> Weights:
    we, n = week_ends(p.dates), int(q["n"])
    picks: list[Pick | None] = []
    for t in we:
        chg = past_return(p.usd, int(t), int(t) - n)
        ok = np.isfinite(chg) and np.isfinite(p.close["it"][t])
        picks.append({"it": 1.0 if chg > 0 else 0.0} if ok else None)
    return hold_choice(len(p.dates), we, picks, ["it"])


def psu_vs_private(p: Panel, q: Point) -> Weights:
    we, n, mode = week_ends(p.dates), int(q["n"]), q["mode"]
    picks: list[Pick | None] = []
    for t in we:
        a, b = past_return(p.close["psubank"], int(t), int(t) - n), past_return(p.close["bank"], int(t), int(t) - n)
        if not (np.isfinite(a) and np.isfinite(b)):
            picks.append(None)
            continue
        psu = (a > b) if mode == "momentum" else (a < b)
        picks.append({"psubank": 1.0} if psu else {"bank": 1.0})
    return hold_choice(len(p.dates), we, picks, ["psubank", "bank"])


def grid(**axes: tuple[object, ...]) -> list[Point]:
    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


@dataclass
class Idea6:
    grid: list[Point]
    weights: Callable[[Panel, Point], Weights]
    pre_sample: bool


IDEAS6: dict[str, Idea6] = {
    "sector_momentum": Idea6(grid(L=(3, 6, 12), k=(2, 3)), sector_momentum, False),
    "sector_reversal": Idea6(grid(n=(5, 21), k=(2, 3)), sector_reversal, False),
    "low_vol": Idea6(grid(n=(60, 250), k=(2, 3)), low_vol, False),
    "seasonality": Idea6(grid(k=(2, 3)), seasonality, False),
    "near_high": Idea6(grid(k=(2, 3)), near_high, False),
    "midcaps": Idea6(grid(index=("mid50", "next50"), mode=("always", 6, 12)), midcaps, True),
    "rupee_it": Idea6(grid(n=(5, 20, 60)), rupee_it, True),
    "psu_vs_private": Idea6(grid(n=(20, 60), mode=("momentum", "reversal")), psu_vs_private, False),
}
assert len(IDEAS6) == 8
assert sum(len(i.grid) for i in IDEAS6.values()) == 31


def daily(p: Panel, idea: Idea6, q: Point) -> np.ndarray:
    return book6(p, idea.weights(p, q))


# ------------------------------------------------------------------ fit and test


def beyond(
    p: Panel, r: np.ndarray, lo: int, hi: int, beta: float | None = None
) -> tuple[np.ndarray, np.ndarray, float]:
    months, x = monthly(p.dates, r, lo, hi)
    _, mk = monthly(p.dates, np.where(np.isfinite(r), market(p.nifty), np.nan), lo, hi)
    out, b = excess_over_market(months, x, mk, beta)
    return months, out, b


def passes6(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA6)


def fit6(name: str, p: Panel) -> dict[str, Any]:
    idea = IDEAS6[name]
    rows = []
    for q in idea.grid:
        r = daily(p, idea, q)
        months, x, b = beyond(p, r, *FIT6)
        s = summarise(months, x)
        row: dict[str, Any] = {**q, **s, "beta": b}
        ok = qualifies(s)
        if idea.pre_sample:
            _, px, pb = beyond(p, r, *PRE6)
            row["pre_sample"] = {"months": len(px), "ann_return": float(px.mean() * 12), "beta": pb}
            ok = ok and bool(px.mean() > 0)
        row["qualifies"] = ok
        rows.append(row)
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {
        "idea": name,
        "fit": list(FIT6),
        "pre_sample_window": list(PRE6) if idea.pre_sample else None,
        "grid_points": len(rows),
        "qualifying": len(good),
        "frozen": frozen,
        "grid": rows,
    }


def test6(name: str, rule: dict[str, Any], p: Panel) -> dict[str, Any]:
    idea = IDEAS6[name]
    q = {k: rule[k] for k in rule["params"]}
    hi = int(p.dates[-1])

    def run(panel: Panel, lo: int = TEST_START6, top: int = hi) -> dict[str, Any]:
        months, x, _ = beyond(panel, daily(panel, idea, q), lo, top, rule["beta"])
        return {**summarise(months, x), "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]}

    main = run(p)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(p, cost_scale=2.0)),
        "2019_2022": run(p, TEST_START6, 20221231),
        "2023_on": run(p, 20230101, hi),
    }
    return {
        "idea": name,
        "rule": q,
        "beta": rule["beta"],
        "test": [TEST_START6, hi],
        **main,
        "bar": ALPHA6,
        "passes": passes6(main),
        "checks": {k: {c: v[c] for c in keep} for k, v in checks.items()},
    }


def download(data_dir: Path = DATA6) -> None:
    import urllib.parse
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    for name, t in TICKERS6.items():
        url = CHART_URL.format(t=urllib.parse.quote(t), now=now)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            (data_dir / f"{name}.json").write_bytes(resp.read())
        print("downloaded", name, t)
    save(OUT6 / "source_md5.json", md5s6(data_dir))


def main(stage: str) -> None:
    if stage == "download":
        download()
        return
    p = load()
    if stage == "fit":
        for name in IDEAS6:
            out = fit6(name, p)
            save(OUT6 / f"{name}_fit.json", out)
            fz = out["frozen"]
            print(
                name,
                "qualifying",
                out["qualifying"],
                "of",
                out["grid_points"],
                "frozen",
                fz and {k: fz[k] for k in IDEAS6[name].grid[0]},
            )
        return
    if stage == "freeze":
        frozen = {}
        for name, idea in IDEAS6.items():
            fz = json.loads((OUT6 / f"{name}_fit.json").read_text())["frozen"]
            if fz is not None:
                params = list(idea.grid[0])
                frozen[name] = {
                    **{k: fz[k] for k in params},
                    "params": params,
                    "beta": fz["beta"],
                    "fit_sharpe": fz["sharpe"],
                }
        save(OUT6 / "frozen.json", frozen)
        print(json.dumps(frozen, indent=1))
        return
    if stage == "test":
        path = OUT6 / "frozen.json"
        if not path.exists():
            raise SystemExit("no frozen rules: commit results/round6/frozen.json before the test")
        for name, rule in json.loads(path.read_text()).items():
            out = test6(name, rule, p)
            save(OUT6 / f"{name}_test.json", out)
            keys = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
            print(name, json.dumps({k: out[k] for k in keys}), "passes" if out["passes"] else "does not pass")
        return
    raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main(sys.argv[1])
