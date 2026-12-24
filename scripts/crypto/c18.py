"""Crypto round C18: buy a Binance USDT perpetual after its price and its open interest both fell sharply over four
hours (a leverage flush), hold 24 or 72 hours (docs/crypto/C18_plan.md)."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any

import binance_metrics as bm
import c1
import c12
import c14
import c17
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import excess_over_market, monthly, newey_west_t, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C18"
START, END = 20200901, 20261201  # hourly grid from 00:00 UTC of START to 00:00 UTC of END
FIT = (20201001, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 33
GRID = (24, 72)
TOP, METRIC_DAYS, WIN, LOOK, MIN_LOOK, Z = 20, 31, 4, 720, 600, -2.0
SIDE = c14.PERP_SIDE
MIN_TRADES, MIN_COVER = 100, 0.95
BTC = "BTCUSDT"


@dataclass
class Trade:
    coin: int
    signal: int  # hour index the flush is read at
    entry: int  # hour index bought at (its close)
    exit: int  # hour index sold at (its close)
    size: float
    price: float  # price return per unit
    fund: float  # funding paid per unit
    btc: float  # the Bitcoin perpetual over the same hours

    def net(self, scale: float = 1.0) -> float:
        return self.price - self.fund - 2 * SIDE * scale


def universe(
    days: np.ndarray, syms: list[str], pclose: np.ndarray, pqvol: np.ndarray, start: dict[str, int]
) -> dict[int, list[int]]:
    """{day: columns of the coins that can be bought that day}, from daily candles up to the day before."""
    ok = c17.eligible(syms, pclose)
    medv = pd.DataFrame(pqvol).rolling(30, min_periods=20).median().to_numpy()
    ed = c12.epoch_days(days)
    none = 10**9
    sd = np.array([int(c12.epoch_days(np.array([start[s]]))[0]) if s in start else none for s in syms])
    out = {}
    for t in range(1, len(days)):
        if not START <= days[t] < END:
            continue
        cand = np.where(ok[t - 1] & np.isfinite(medv[t - 1]) & (sd + METRIC_DAYS <= ed[t]))[0]
        out[int(days[t])] = [int(j) for j in cand[np.argsort(-medv[t - 1, cand], kind="stable")[:TOP]]]
    return out


def move_z(x: np.ndarray) -> np.ndarray:
    """Four-hour log move at each hour over the standard deviation of the 720 hourly values ending four hours before."""
    out = np.full(len(x), np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        mv = np.full(len(x), np.nan)
        mv[WIN:] = np.log(x[WIN:] / x[:-WIN])
        sd = pd.Series(mv).rolling(LOOK, min_periods=MIN_LOOK).std(ddof=1).shift(WIN).to_numpy()
        ok = sd > 0
        out[ok] = mv[ok] / sd[ok]
    return out


def simulate(
    hits: np.ndarray, close: np.ndarray, fund: np.ndarray, btc: np.ndarray, size: np.ndarray, coin: int, hold: int,
    lag: int = 1,
) -> list[Trade]:  # fmt: skip
    """Trades in one coin. hits[h]: a signal at hour h with the coin in that day's universe; size[h]: 1/n that day.

    Bought lag hours after the signal, sold hold hours later or at the contract's last close if it stops trading;
    signals before the sale are ignored."""
    out: list[Trade] = []
    have = np.where(np.isfinite(close))[0]
    if not len(have):
        return out
    last, n = int(have[-1]), len(close)
    ff = pd.Series(close).ffill().to_numpy()
    cumf = np.cumsum(np.nan_to_num(fund))
    free = 0
    for h in np.where(hits)[0]:
        e = int(h) + lag
        if h < free or e >= n or not np.isfinite(close[e]):
            continue
        x = e + hold
        if x >= n and last == n - 1:
            continue  # the hold runs past the end of the data
        x = min(x, last)
        if x <= e:
            continue
        free = x
        out.append(Trade(coin, int(h), e, x, float(size[h]), float(ff[x] / close[e] - 1.0), float(cumf[x] - cumf[e]),
                         float(btc[x] / btc[e] - 1.0)))  # fmt: skip
    return out


def book(trades: list[Trade], closes: dict[int, np.ndarray], funds: dict[int, np.ndarray], n: int, scale: float = 1.0,
         part: str = "net") -> np.ndarray:  # fmt: skip
    """The book's return in each hour (the bar that ends at it), per unit of capital."""
    out = np.zeros(n)
    for tr in trades:
        c = pd.Series(closes[tr.coin][tr.entry : tr.exit + 1]).ffill().to_numpy()
        if part in ("net", "gross", "price"):
            out[tr.entry + 1 : tr.exit + 1] += tr.size * np.diff(c) / c[0]
        if part in ("net", "gross", "fund"):
            out[tr.entry + 1 : tr.exit + 1] -= tr.size * np.nan_to_num(funds[tr.coin][tr.entry + 1 : tr.exit + 1])
        if part == "net":
            out[tr.entry] -= tr.size * SIDE * scale
            out[tr.exit] -= tr.size * SIDE * scale
    return out


def to_days(hourly: np.ndarray, h0: int) -> tuple[np.ndarray, np.ndarray]:
    """(YYYYMMDD, sum of the day's 24 bars); the bar ending at 00:00 belongs to the day before."""
    nd = (len(hourly) - 1) // 24
    r = hourly[1 : nd * 24 + 1].reshape(nd, 24).sum(axis=1)
    d = pd.to_datetime(np.arange(nd) + h0 // 24, unit="D")
    return np.array([int(x.strftime("%Y%m%d")) for x in d]), r


def gap(flush: list[Trade], plain: list[Trade]) -> dict[str, float]:
    """Mean net return per trade of flush trades less plain falls, with a t clustered by entry day."""
    if not flush or not plain:
        return {"flush_mean": float("nan"), "plain_mean": float("nan"), "gap": float("nan"), "t_by_day": float("nan")}
    a, b = np.array([t.net() for t in flush]), np.array([t.net() for t in plain])
    day = np.array([t.entry // 24 for t in flush] + [t.entry // 24 for t in plain])
    infl = np.r_[(a - a.mean()) / len(a), -(b - b.mean()) / len(b)]
    se = float(np.sqrt(sum(infl[day == d].sum() ** 2 for d in np.unique(day))))
    g = float(a.mean() - b.mean())
    return {"flush_mean": float(a.mean()), "plain_mean": float(b.mean()), "gap": g, "t_by_day": g / se if se else 0.0}


def within(trades: list[Trade], h0: int, lo: int, hi: int) -> list[Trade]:
    """Trades bought and sold inside the window of days."""
    a, b = bm.hour_of(lo) - h0, bm.hour_of(hi) + 24 - h0
    return [t for t in trades if t.entry >= a and t.exit <= b]


class Panel:
    """Signals, prices and funding of every coin that is ever in the universe, on one hourly grid."""

    def __init__(self, upto: int) -> None:
        """upto: last day whose data is read (YYYYMMDD), so that the fit never touches later data."""
        days, self.syms, pclose, pqvol = c12.perp_panel()
        keep = days <= upto
        days, pclose, pqvol = days[keep], pclose[keep], pqvol[keep]
        uni = universe(days, self.syms, pclose, pqvol, bm.starts(self.syms))
        self.h0 = bm.hour_of(START)
        self.n = bm.hour_of(int(days[-1])) + 24 - self.h0 + 1
        self.coins = sorted({j for v in uni.values() for j in v})
        self.size = np.zeros(self.n)
        self.member = {j: np.zeros(self.n, dtype=bool) for j in self.coins}
        for d, js in uni.items():
            a = bm.hour_of(d) - self.h0
            if js:
                self.size[a : a + 24] = 1.0 / len(js)
            for j in js:
                self.member[j][a : a + 24] = True
        self.close = {j: bm.load("close", self.syms[j], self.h0, self.n) for j in self.coins}
        self.btc = pd.Series(bm.load("close", BTC, self.h0, self.n)).ffill().to_numpy()
        self.zr, self.zo = {}, {}
        for j in self.coins:
            self.zr[j] = move_z(self.close[j])
            self.zo[j] = move_z(bm.load("oi", self.syms[j], self.h0, self.n))
        self.fund = self._funding()

    def _funding(self) -> dict[int, np.ndarray]:
        z = np.load(c12.UM / "funding.npz")
        hr = -(-(np.round(z["time"] / 60_000).astype(np.int64)) // 60) - self.h0
        out = {}
        for j in self.coins:
            f = np.zeros(self.n)
            ok = (z["sym"] == self.syms[j]) & (hr >= 0) & (hr < self.n)
            np.add.at(f, hr[ok], z["rate"][ok])
            out[j] = f
        return out

    def trades(self, hold: int, flush: bool = True, lag: int = 1) -> list[Trade]:
        out = []
        for j in self.coins:
            with np.errstate(invalid="ignore"):
                fall = self.member[j] & (self.zr[j] <= Z)
                hit = fall & (self.zo[j] <= Z if flush else self.zo[j] > Z)
            out += simulate(hit, self.close[j], self.fund[j], self.btc, self.size, j, hold, lag)
        return sorted(out, key=lambda t: (t.entry, t.coin))

    def coverage(self, lo: int, hi: int) -> float:
        a, b = bm.hour_of(lo) - self.h0, bm.hour_of(hi) + 24 - self.h0
        have = tot = 0
        for j in self.coins:
            m = self.member[j][a:b]
            tot += int(m.sum())
            have += int((m & np.isfinite(self.zr[j][a:b]) & np.isfinite(self.zo[j][a:b])).sum())
        return have / max(1, tot)

    def monthly(self, trades: list[Trade], lo: int, hi: int, scale: float = 1.0, part: str = "net") -> Any:
        d, r = to_days(book(trades, self.close, self.fund, self.n, scale, part), self.h0)
        return monthly(d, r, lo, hi)


def describe(p: Panel, trades: list[Trade], plain: list[Trade], lo: int, hi: int) -> dict[str, Any]:
    m, net = p.monthly(trades, lo, hi)
    inw = within(trades, p.h0, lo, hi)
    d, rb = to_days(np.r_[0.0, np.diff(p.btc) / p.btc[:-1]], p.h0)
    _, b = monthly(d, rb, lo, hi)
    x, beta = excess_over_market(m, net, b)
    a, z = bm.hour_of(lo) - p.h0, bm.hour_of(hi) + 24 - p.h0
    held = np.zeros(p.n, dtype=bool)
    for t in trades:
        held[t.entry + 1 : t.exit + 1] = True
    btc_col = p.syms.index(BTC)
    parts = {k: p.monthly(trades, lo, hi, part=k)[1] for k in ("gross", "price", "fund")}
    return {"trades": len(inw), "coins_traded": len({t.coin for t in inw}),
            "mean_net_per_trade": float(np.mean([t.net() for t in inw])) if inw else None,
            "share_trades_up": float(np.mean([t.net() > 0 for t in inw])) if inw else None,
            "mean_price_less_btc_per_trade": float(np.mean([t.price - t.btc for t in inw])) if inw else None,
            "share_hours_invested": float(held[a + 1 : z + 1].mean()), "before_costs": summarise(m, parts["gross"]),
            "price_part_ann": float(parts["price"].mean() * 12), "funding_part_ann": float(parts["fund"].mean() * 12),
            "gap_against_plain_falls": {**gap(inw, within(plain, p.h0, lo, hi)),
                                        "plain_trades": len(within(plain, p.h0, lo, hi))},
            "beta_to_btc": beta, "beyond_btc_ann": float(x.mean() * 12), "beyond_btc_t_nw": newey_west_t(x),
            "btc_only": summarise(*p.monthly([t for t in trades if t.coin == btc_col], lo, hi)),
            "other_coins": summarise(*p.monthly([t for t in trades if t.coin != btc_col], lo, hi)),
            "after_tax_30pct_positive_months": summarise(m, c14.after_tax(net))}  # fmt: skip


def download() -> None:
    days, syms, pclose, pqvol = c12.perp_panel()
    uni = universe(days, syms, pclose, pqvol, bm.starts(syms))
    first: dict[str, int] = {}
    last: dict[str, int] = {}
    for d, js in uni.items():
        for j in js:
            first.setdefault(syms[j], d)
            last[syms[j]] = d
    back = {s: int((pd.Timestamp(str(d)) - pd.Timedelta(days=METRIC_DAYS + 1)).strftime("%Y%m%d")) for s, d in
            first.items()}  # fmt: skip
    print(len(first), "coins", flush=True)
    bm.fetch_closes(sorted(first))
    bm.fetch_oi({s: (max(back[s], bm.starts(syms)[s]), last[s]) for s in sorted(first)})


def show(name: str, s: dict[str, Any], d: dict[str, Any]) -> None:
    g = d["gap_against_plain_falls"]
    print(name, f"{s['ann_return']:.3f} t {s['t_nw']:.2f} sh {s['sharpe']:.2f} {s['years_up']}/{s['years']}",
          f"gross {d['before_costs']['ann_return']:.3f} trades {d['trades']} per trade {g['flush_mean']:.4f}",
          f"plain {g['plain_mean']:.4f} gap t {g['t_by_day']:.2f} beta {d['beta_to_btc']:.2f}",
          f"beyond {d['beyond_btc_ann']:.3f} (t {d['beyond_btc_t_nw']:.2f}) inv {d['share_hours_invested']:.2f}",
          f"btc {d['btc_only']['ann_return']:.3f} others {d['other_coins']['ann_return']:.3f}")  # fmt: skip


def run(stage: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        download()
        return
    p = Panel(TEST[1] if stage == "test" else FIT[1])
    if stage == "check":
        cnt = {f"H{h}": len(within(p.trades(h), p.h0, *FIT)) for h in GRID}
        cov = p.coverage(*FIT)
        res = {"coins_in_universe_fit": len(p.coins), "coverage_fit": cov, "flush_trades_fit": cnt,
               "passes": bool(cov >= MIN_COVER and min(cnt.values()) >= MIN_TRADES)}  # fmt: skip
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for h in GRID:
            tr = p.trades(h)
            s = summarise(*p.monthly(tr, *FIT))
            d = describe(p, tr, p.trades(h, flush=False), *FIT)
            ok = qualifies(s) and d["gap_against_plain_falls"]["gap"] > 0
            out["grid"][f"H{h}"] = {**s, **d, "qualifies": bool(ok)}
            show(f"H{h}", s, d)
        good = [k for k, v in out["grid"].items() if v["qualifies"]]
        out["frozen"] = max(good, key=lambda k: out["grid"][k]["sharpe"]) if good else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print("frozen", out["frozen"])
        return
    name = json.loads((OUT / "fit.json").read_text())["frozen"]
    if name is None:
        raise SystemExit("nothing qualified on the fit; no test")
    hold = int(name[1:])
    tr = p.trades(hold)
    m, r = p.monthly(tr, *TEST)
    half = len(m) // 2
    res = {"idea": "leverage_flush", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, p.monthly(tr, *TEST, scale=1.5)[1], 0.05 / CRYPTO_N),
           "costs_x2": summarise(*p.monthly(tr, *TEST, scale=2.0)),
           "bought_an_hour_later": summarise(*p.monthly(p.trades(hold, lag=2), *TEST)),
           "first_half": summarise(m[:half], r[:half]), "second_half": summarise(m[half:], r[half:]),
           **describe(p, tr, p.trades(hold, flush=False), *TEST)}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_leverage_flush.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    show(name, res, res)
    print(f"p {res['p_one_sided']:.5f} boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])


if __name__ == "__main__":
    run(sys.argv[1])
