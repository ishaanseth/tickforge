"""Crypto round C19: dated-futures cash-and-carry held to expiry on Binance's coin-margined quarterlies
(docs/crypto/C19_plan.md). Long the coin, short an equal-dollar inverse quarterly, held to settlement.

python c19.py fetch    # quarterly and index candles into data/crypto/binance_cm/ (outside git)
python c19.py build    # data/crypto/binance_cm/klines.npz
python c19.py check | fit | test
"""

from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import c1
import numpy as np
import pandas as pd
from binance import _get, listing

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C19"
CM = c1.ROOT / "data" / "crypto" / "binance_cm"
SPOT = c1.ROOT / "data" / "crypto" / "binance" / "daily.npz"
URL = "https://data.binance.vision/"
FIT = (20200601, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 37
GRID = (0.0, 0.05, 0.10)
COINS = ("BTC", "ETH", "XRP", "BNB", "LINK", "ADA", "LTC", "DOT", "BCH")
SPOT_SIDE, FUT_SIDE = 0.003, 0.0007
SIDE = SPOT_SIDE + FUT_SIDE  # one side of the hedged position
FIFTH, MIN_CANDLES, MIN_DAYS_LEFT = 5, 3, 60.0
TAX, TDS = 0.30, 0.01
CAL = (20200101, 20261231)
DAY_MS, HOUR_MS = 86_400_000, 3_600_000


# ---------------------------------------------------------------- download and build


def _sym_re(kind: str) -> str:
    return {"cm": r"(?:" + "|".join(COINS) + r")USD_\d{6}", "um": r"(?:BTC|ETH)USDT_\d{6}"}[kind]


def expiry(sym: str) -> int:
    """YYYYMMDD of a quarterly from its name (BTCUSD_201225 -> 20201225)."""
    return 20000000 + int(sym.split("_")[1])


def _months(prefix: str) -> list[str]:
    return listing(prefix, "<Key>" + re.escape(prefix) + r"[^<]*-(\d{4}-\d{2})\.zip</Key>")


def jobs() -> list[tuple[str, str]]:
    """(remote path, local path) of every file the round needs."""
    out: list[tuple[str, str]] = []
    exp_months: dict[str, set[str]] = {c: set() for c in COINS}
    for kind in ("cm", "um"):
        base = f"data/futures/{kind}/monthly/klines/"
        syms = listing(base, r"<Prefix>" + base + r"(" + _sym_re(kind) + r")/</Prefix>")
        for s in syms:
            e = str(expiry(s))
            ym = f"{e[:4]}-{e[4:6]}"
            exp_months[s.split("USD")[0]].add(ym)
            for m in _months(f"{base}{s}/1d/"):
                out.append((f"{base}{s}/1d/{s}-1d-{m}.zip", f"{kind}/{s}/1d/{m}.zip"))
            out.append((f"{base}{s}/1h/{s}-1h-{ym}.zip", f"{kind}/{s}/1h/{ym}.zip"))
    base = "data/futures/cm/monthly/indexPriceKlines/"
    for c in COINS:
        s = c + "USD"
        for m in _months(f"{base}{s}/1d/"):
            out.append((f"{base}{s}/1d/{s}-1d-{m}.zip", f"index/{s}/1d/{m}.zip"))
        for ym in sorted(exp_months[c]):
            out.append((f"{base}{s}/1h/{s}-1h-{ym}.zip", f"index/{s}/1h/{ym}.zip"))
    return out


def _download(job: tuple[str, str]) -> bool:
    remote, local = job
    f = CM / local
    if f.exists() and f.stat().st_size > 0:
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(3):
        try:
            f.write_bytes(_get(URL + remote))
            return True
        except OSError:
            continue
    return False


def fetch() -> None:
    js = jobs()
    print(len(js), "files", flush=True)
    with ThreadPoolExecutor(16) as ex:
        got = sum(ex.map(_download, js))
    print("downloaded", got, flush=True)


def parse(text: str) -> list[tuple[int, float, float]]:
    """(open time in ms UTC, close, volume) from a klines CSV, header rows skipped."""
    out = []
    for line in io.StringIO(text):
        p = line.strip().split(",")
        if len(p) < 6 or not p[0].isdigit():
            continue
        t = int(p[0])
        out.append((t // 1000 if t > 10**14 else t, float(p[4]), float(p[5])))
    return out


def build() -> None:
    rows: dict[str, list[Any]] = {"sym": [], "freq": [], "t": [], "close": [], "vol": []}
    for z in sorted(CM.glob("*/*/*/*.zip")):
        kind, sym, freq = z.parts[-4], z.parts[-3], z.parts[-2]
        try:
            with zipfile.ZipFile(z) as zf:
                text = zf.read(zf.namelist()[0]).decode()
        except (zipfile.BadZipFile, IndexError):
            continue
        name = sym if kind != "index" else "IDX_" + sym
        for t, c, v in parse(text):
            for k, x in zip(rows, (name, freq, t, c, v), strict=True):
                rows[k].append(x)
    np.savez_compressed(CM / "klines.npz", sym=np.array(rows["sym"]), freq=np.array(rows["freq"]),
                        t=np.array(rows["t"], dtype=np.int64), close=np.array(rows["close"]),
                        vol=np.array(rows["vol"]))  # fmt: skip
    print(len(rows["t"]), len(set(rows["sym"])))


# ---------------------------------------------------------------- panels


def ymd(t_ms: np.ndarray) -> np.ndarray:
    d = pd.to_datetime(t_ms, unit="ms", utc=True)
    return np.asarray(d.year * 10000 + d.month * 100 + d.day, dtype=np.int64)


def epoch_day(d: int) -> int:
    return (date(d // 10000, d // 100 % 100, d % 100) - date(1970, 1, 1)).days


@dataclass
class Market:
    days: np.ndarray  # calendar days CAL[0] .. CAL[1]
    daily: dict[str, np.ndarray] = field(default_factory=dict)  # contract or IDX_<coin>USD -> close per day (NaN)
    hourly: dict[str, dict[int, float]] = field(default_factory=dict)  # -> {open time ms: close}

    def row(self, d: int) -> int:
        return int(np.searchsorted(self.days, d))


def calendar() -> np.ndarray:
    full = pd.date_range(str(CAL[0]), str(CAL[1]), freq="D")
    return np.array([int(x.strftime("%Y%m%d")) for x in full], dtype=np.int64)


def load_market() -> Market:
    z = np.load(CM / "klines.npz")
    mk = Market(calendar())
    sym, freq, t, close = z["sym"], z["freq"], z["t"], z["close"]
    for s in np.unique(sym):
        m = sym == s
        d1 = m & (freq == "1d")
        arr = np.full(len(mk.days), np.nan)
        dd = ymd(t[d1])
        ok = (dd >= CAL[0]) & (dd <= CAL[1])
        arr[np.searchsorted(mk.days, dd[ok])] = close[d1][ok]
        mk.daily[str(s)] = arr
        h1 = m & (freq == "1h")
        mk.hourly[str(s)] = {int(a): float(b) for a, b in zip(t[h1], close[h1], strict=True)}
    return mk


def ffill(x: np.ndarray) -> np.ndarray:
    return np.asarray(pd.Series(x).ffill().to_numpy(), dtype=np.float64)


def settle_hour_ms(exp: int) -> int:
    """Open time of the last hourly candle before delivery (07:00 UTC on the expiry date)."""
    return epoch_day(exp) * DAY_MS + 7 * HOUR_MS


def last_hourly(mk: Market, sym: str, exp: int) -> float:
    """The contract's last hourly close at or before the 07:00 candle of its expiry date (NaN if none that day)."""
    h = mk.hourly.get(sym, {})
    t0 = epoch_day(exp) * DAY_MS
    ts = [t for t in h if t0 <= t <= settle_hour_ms(exp)]
    return h[max(ts)] if ts else float("nan")


def coin_of(sym: str) -> str:
    return sym.split("USD")[0]


def contracts(mk: Market, kind: str) -> list[str]:
    tail = "USD_" if kind == "cm" else "USDT_"
    return sorted(s for s in mk.daily if not s.startswith("IDX_") and tail in s and coin_of(s) in COINS)


def days_left(mk: Market, t: int, exp: int) -> float:
    """Days from the close of row t (00:00 of the next day) to 08:00 on the expiry date."""
    return float(epoch_day(exp) - epoch_day(int(mk.days[t])) - 1) + 8.0 / 24.0


def first_rows(mk: Market, sym: str) -> np.ndarray:
    return np.where(np.isfinite(mk.daily[sym]))[0]


@dataclass
class Slot:
    coin: str
    sym: str
    exp: int
    t: int  # signal row
    e: int  # entry row (t + 1)
    x: int  # last row of the position (expiry day for C19)
    k: int  # coins taking part in the tranche


def siblings(mk: Market, sym: str) -> list[str]:
    """Every contract of the same coin and kind (coin-margined or USDT-margined) as sym."""
    pre = sym.split("_")[0] + "_"
    return [s for s in mk.daily if s.startswith(pre)]


def tranches(mk: Market, chosen: dict[str, list[str]], extra_ok: Any = None) -> dict[int, list[Slot]]:
    """Plan rule 1. chosen: coin -> the contracts used for it, at most one per expiry; a coin takes part only if no
    later-expiring contract of the same kind (siblings) is already listed at the signal ("next quarter").
    extra_ok(coin, t) -> bool adds round-specific conditions. Returns expiry -> slots of coins taking part."""
    by_exp: dict[int, list[str]] = {}
    for syms in chosen.values():
        for s in syms:
            if len(first_rows(mk, s)):
                by_exp.setdefault(expiry(s), []).append(s)
    out: dict[int, list[Slot]] = {}
    for exp, syms in sorted(by_exp.items()):
        lead = min(syms, key=lambda s: int(first_rows(mk, s)[0]))
        fr = first_rows(mk, lead)
        if len(fr) < FIFTH:
            continue
        t = int(fr[FIFTH - 1])
        if t + 1 >= len(mk.days) or days_left(mk, t + 1, exp) < MIN_DAYS_LEFT:
            continue
        slots = []
        for s in syms:
            c = coin_of(s)
            if int((first_rows(mk, s) <= t).sum()) < MIN_CANDLES:
                continue
            later = [
                o for o in siblings(mk, s) if expiry(o) > exp and len(first_rows(mk, o)) and first_rows(mk, o)[0] <= t
            ]
            if later or (extra_ok is not None and not extra_ok(c, t)):
                continue
            slots.append(Slot(c, s, exp, t, t + 1, mk.row(exp), 0))
        for sl in slots:
            sl.k = len(slots)
        if slots:
            out[exp] = slots
    return out


# ---------------------------------------------------------------- C19 positions


def cm_chosen(mk: Market) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {c: [] for c in COINS}
    for s in contracts(mk, "cm"):
        out[coin_of(s)].append(s)
    return out


def settle_price(mk: Market, sl: Slot) -> float:
    """Settlement proxy: the index's hourly close at 08:00 on the expiry date; the contract's own if that is missing."""
    i = mk.hourly.get("IDX_" + sl.coin + "USD", {}).get(settle_hour_ms(sl.exp), float("nan"))
    return i if np.isfinite(i) else last_hourly(mk, sl.sym, sl.exp)


def basis_signal(mk: Market, sl: Slot) -> float:
    f = mk.daily[sl.sym][sl.t]
    i = mk.daily["IDX_" + sl.coin + "USD"][sl.t]
    return float((f / i - 1.0) * 365.0 / days_left(mk, sl.t, sl.exp))


def carry_path(mk: Market, sl: Slot) -> np.ndarray | None:
    """Plan rule 4: gross USD value of one position on rows e .. x (1 at entry), or None if it cannot be entered."""
    f = ffill(mk.daily[sl.sym])
    i = ffill(mk.daily["IDX_" + sl.coin + "USD"])
    f0, i0 = mk.daily[sl.sym][sl.e], mk.daily["IDX_" + sl.coin + "USD"][sl.e]
    if not (np.isfinite(f0) and np.isfinite(i0)):
        return None
    r = np.arange(sl.e, sl.x + 1)
    v = i[r] * (1.0 / i0 + 1.0 / f[r] - 1.0 / f0)
    st = settle_price(mk, sl)
    if np.isfinite(st):
        v[-1] = st / i0 + 1.0 - st / f0
    return np.asarray(v, dtype=np.float64)


@dataclass
class Pos:
    slot: Slot
    gross: np.ndarray  # USD value on rows e .. x, gross of costs, 1 at entry
    cost_in: float  # charged on row e
    cost_out: float  # share of the final value charged on row x
    tds_base: float  # value sold on row x that bears 1% TDS (worst case)
    tds_in: float = 0.0  # value sold on row e that bears 1% TDS

    def net(self, scale: float = 1.0) -> np.ndarray:
        v = self.gross - self.cost_in * scale
        v[-1] -= self.cost_out * scale * self.gross[-1]
        return np.asarray(v, dtype=np.float64)


def c19_positions(mk: Market, h: float, only: str | None = None) -> list[Pos]:
    out = []
    for slots in tranches(mk, cm_chosen(mk)).values():
        for sl in slots:
            if only is not None:
                if sl.coin != only:
                    continue
                sl = Slot(sl.coin, sl.sym, sl.exp, sl.t, sl.e, sl.x, 1)
            b = basis_signal(mk, sl)
            cost = 2 * SIDE * 365.0 / days_left(mk, sl.t, sl.exp)
            if not np.isfinite(b) or b - cost <= h:
                continue
            g = carry_path(mk, sl)
            if g is None:
                continue
            i = ffill(mk.daily["IDX_" + sl.coin + "USD"])
            st = settle_price(mk, sl)
            spot_sold = (st if np.isfinite(st) else i[sl.x]) / i[sl.e]  # the coin sold at settlement, per dollar
            out.append(Pos(sl, g, SIDE, SIDE, float(spot_sold)))
    return out


# ---------------------------------------------------------------- book


def book(n: int, pos: list[Pos], scale: float = 1.0, gross: bool = False, tax: str = "") -> np.ndarray:
    """Plan rule 5: daily book return, each live tranche half the book, value-weighted within a tranche.
    tax: "" none; "tax" 30% of each position's gain at exit; "tds" that plus 1% TDS treated as lost."""
    by_exp: dict[int, list[Pos]] = {}
    for p in pos:
        by_exp.setdefault(p.slot.exp, []).append(p)
    r = np.zeros(n)
    for ps in by_exp.values():
        k = ps[0].slot.k
        e, x = ps[0].slot.e, max(p.slot.x for p in ps)
        tv = np.full(x - e + 2, 1.0)  # tranche value on rows e - 1 .. x, cash slots worth 1
        tv[1:] = (k - len(ps)) / k
        for p in ps:
            v = p.gross.copy() if gross else p.net(scale)
            if tax:
                g = v[-1] - 1.0
                v[-1] -= TAX * max(g, 0.0)
                if tax == "tds":
                    v = v - TDS * p.tds_in
                    v[-1] -= TDS * p.tds_base
            full = np.full(x - p.slot.e + 1, v[-1])
            full[: len(v)] = v
            tv[1:] += full / k
        r[e : x + 1] += 0.5 * (tv[1:] / tv[:-1] - 1.0)
    return r


def live_max(n: int, pos: list[Pos]) -> int:
    live = np.zeros(n, dtype=np.int64)
    for exp in {p.slot.exp for p in pos}:
        ps = [p for p in pos if p.slot.exp == exp]
        live[ps[0].slot.e : max(p.slot.x for p in ps) + 1] += 1
    return int(live.max()) if len(pos) else 0


def stats(mk: Market, pos: list[Pos], lo: int, hi: int) -> dict[str, Any]:
    n = len(mk.days)
    m, r = monthly(mk.days, book(n, pos), lo, hi)
    s = summarise(m, r)
    _, g = monthly(mk.days, book(n, pos, gross=True), lo, hi)
    _, tx = monthly(mk.days, book(n, pos, tax="tax"), lo, hi)
    _, td = monthly(mk.days, book(n, pos, tax="tds"), lo, hi)
    sel = [p for p in pos if lo <= mk.days[p.slot.e] <= hi]
    inv = np.zeros(n, dtype=bool)
    for p in pos:
        inv[p.slot.e : p.slot.x + 1] = True
    w = (mk.days >= lo) & (mk.days <= hi)
    return {**s, "qualifies": qualifies(s), "before_costs": summarise(m, g),
            "after_tax_30pct": summarise(m, tx), "after_tax_30pct_tds_lost": summarise(m, td),
            "positions": len(sel), "tranches": len({p.slot.exp for p in sel}),
            "share_days_invested": float(inv[w].mean()), "max_live_tranches": live_max(n, pos)}  # fmt: skip


# ---------------------------------------------------------------- data check


def clean_share(mk: Market, syms: list[str], t: int, x: int) -> float:
    ok = np.ones(x - t + 1, dtype=bool)
    for s in syms:
        ok &= np.isfinite(mk.daily[s][t : x + 1])
    return float(ok.mean())


def settle_gap(mk: Market, sym: str) -> float:
    exp = expiry(sym)
    i = mk.hourly.get("IDX_" + coin_of(sym) + "USD", {}).get(settle_hour_ms(exp), float("nan"))
    return abs(last_hourly(mk, sym, exp) / i - 1.0)


def data_check(mk: Market) -> dict[str, Any]:
    slots = [s for ss in tranches(mk, cm_chosen(mk)).values() for s in ss if FIT[0] <= mk.days[s.e] <= FIT[1]]
    clean = [s for s in slots if clean_share(mk, [s.sym, "IDX_" + s.coin + "USD"], s.t, s.x - 1) >= 0.95]
    exp_fit = [s for s in contracts(mk, "cm") if FIT[0] <= expiry(s) <= FIT[1]]
    gaps = {s: settle_gap(mk, s) for s in exp_fit}
    within = [s for s, g in gaps.items() if np.isfinite(g) and g <= 0.005]
    share = len(within) / len(gaps) if gaps else 0.0
    return {"fit_positions_possible": len(slots), "fit_positions_clean": len(clean),
            "tranches_in_fit": sorted({s.exp for s in slots}),
            "contracts_expiring_in_fit": len(gaps), "settlement_within_0.5pct": len(within),
            "share_settlement_within_0.5pct": share,
            "settlement_gap_max": float(np.nanmax(list(gaps.values()))) if gaps else None,
            "settlement_failures": {s: g for s, g in gaps.items() if not (np.isfinite(g) and g <= 0.005)},
            "passes": bool(len(clean) >= 8 and share >= 0.9)}  # fmt: skip


# ---------------------------------------------------------------- reports


def spot_gap(mk: Market, pos: list[Pos]) -> float:
    """Median absolute gap between Binance's spot close (USDT pair) and the index close on entry days."""
    z = np.load(SPOT)
    gaps = []
    for p in pos:
        m = (z["sym"] == p.slot.coin + "USDT") & (z["day"] == mk.days[p.slot.e])
        if m.any():
            gaps.append(abs(float(z["close"][m][0]) / mk.daily["IDX_" + p.slot.coin + "USD"][p.slot.e] - 1.0))
    return float(np.median(gaps)) if gaps else float("nan")


def entry_report(mk: Market, pos: list[Pos], lo: int, hi: int) -> dict[str, Any]:
    sel = [p for p in pos if lo <= mk.days[p.slot.e] <= hi]
    if not sel:
        return {}
    ann = [basis_signal(mk, p.slot) for p in sel]
    locked = [1.0 - mk.daily["IDX_" + p.slot.coin + "USD"][p.slot.e] / mk.daily[p.slot.sym][p.slot.e] for p in sel]
    final = [float(p.net()[-1] - 1.0) for p in sel]
    return {"mean_ann_basis_at_signal": float(np.mean(ann)), "mean_locked_return_per_position": float(np.mean(locked)),
            "mean_realised_return_per_position_net": float(np.mean(final)),
            "worst_position_net": float(np.min(final)), "spot_vs_index_gap_median": spot_gap(mk, sel)}  # fmt: skip


def halves(mk: Market, r: np.ndarray, lo: int, hi: int) -> dict[str, Any]:
    m, x = monthly(mk.days, r, lo, hi)
    k = len(m) // 2
    return {"first_half": summarise(m[:k], x[:k]), "second_half": summarise(m[k:], x[k:])}


def run(stage: str) -> None:
    if stage in ("fetch", "build"):
        {"fetch": fetch, "build": build}[stage]()
        return
    mk = load_market()
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(mk)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print({k: v for k, v in res.items() if k != "tranches_in_fit"})
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    n = len(mk.days)
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for h in GRID:
            name = f"h{round(h * 100)}"
            pos = c19_positions(mk, h)
            o = {**stats(mk, pos, *FIT), **entry_report(mk, pos, *FIT)}
            o["bitcoin_only"] = summarise(*monthly(mk.days, book(n, c19_positions(mk, h, only="BTC")), *FIT))
            out["grid"][name] = o
            print(name, f"{o['ann_return']:.4f} t {o['t_nw']:.2f} sh {o['sharpe']:.2f} {o['years_up']}/{o['years']}",
                  f"gross {o['before_costs']['ann_return']:.4f} pos {o['positions']}",
                  f"inv {o['share_days_invested']:.2f} btc {o['bitcoin_only']['ann_return']:.4f}",
                  f"live {o['max_live_tranches']}", o["qualifies"])  # fmt: skip
        ok = [k for k, v in out["grid"].items() if v["qualifies"]]
        out["frozen"] = max(ok, key=lambda k: out["grid"][k]["sharpe"]) if ok else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print("frozen", out["frozen"])
        return
    f = json.loads((OUT / "fit.json").read_text())
    name = f["frozen"]
    if name is None:
        raise SystemExit("nothing qualified on the fit; no test")
    h = GRID[[f"h{round(g * 100)}" for g in GRID].index(name)]
    pos = c19_positions(mk, h)
    m, r = monthly(mk.days, book(n, pos), *TEST)
    _, r15 = monthly(mk.days, book(n, pos, scale=1.5), *TEST)
    _, r20 = monthly(mk.days, book(n, pos, scale=2.0), *TEST)
    st = stats(mk, pos, *TEST)
    res = {"idea": "carry_to_expiry", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, 0.05 / CRYPTO_N), "costs_x2": summarise(m, r20),
           **{k: st[k] for k in ("before_costs", "after_tax_30pct", "after_tax_30pct_tds_lost", "positions",
                                 "tranches", "share_days_invested", "max_live_tranches")},
           **entry_report(mk, pos, *TEST), **halves(mk, book(n, pos), *TEST),
           "bitcoin_only": summarise(*monthly(mk.days, book(n, c19_positions(mk, h, only="BTC")), *TEST))}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_carry_to_expiry.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(name, f"{res['ann_return']:.4f} t {res['t_nw']:.2f} p {res['p_one_sided']:.6f}",
          f"boot {res['p_bootstrap']:.5f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
