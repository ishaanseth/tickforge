"""Crypto round C16: short new Binance USDT perpetuals against a long BTCUSDT perpetual, D days from the day after
listing (Miller 1977; docs/crypto/C16_plan.md)."""

from __future__ import annotations

import json
import sys
from typing import Any

import c1
import c6
import c12
import c14
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C16"
FIT = (20200601, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 32
GRID = (10, 30)
MIN_EVENTS = 40
BTC = "BTCUSDT"
PREFIXES = ("1000000", "1000", "1M")
INDEX = {"BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT"}
WEEKEND_RATIO, MIN_WEEKEND = 0.40, 8


def first_close(pclose: np.ndarray) -> np.ndarray:
    """Row of each contract's first close; -1 if it never has one."""
    have = np.isfinite(pclose)
    return np.where(have.any(axis=0), have.argmax(axis=0), -1)


def renamed(syms: list[str], first: np.ndarray) -> np.ndarray:
    """A 1000000 / 1000 / 1M prefixed contract whose unprefixed name listed on or before it."""
    col = {s: i for i, s in enumerate(syms)}
    out = np.zeros(len(syms), dtype=bool)
    for j, s in enumerate(syms):
        for pre in PREFIXES:
            base = s[len(pre) :]
            if s.startswith(pre) and base in col and base != s:
                b = col[base]
                if first[b] >= 0 and first[b] <= first[j]:
                    out[j] = True
                break
    return out


def events(syms: list[str], pclose: np.ndarray) -> list[tuple[int, int]]:
    """(contract column, listing row t) for each new perpetual of rules 1 to 3 of the plan, by listing row."""
    first = first_close(pclose)
    drop = c6.excluded(syms) | renamed(syms, first) | (first <= 0)
    if BTC in syms:
        drop[syms.index(BTC)] = True
    out = []
    for j in np.where(~drop)[0]:
        t = int(first[j])
        if t + 1 < len(pclose) and np.isfinite(pclose[t + 1, j]):
            out.append((int(j), t))
    return sorted(out, key=lambda e: (e[1], e[0]))


def books(syms: list[str], pclose: np.ndarray, evs: list[tuple[int, int]], hold: int) -> np.ndarray:
    """Weights held over each day: -1/n on each of the n active new perpetuals, +1 on BTCUSDT when n > 0.

    An event listed on row t is active on rows t + 2 .. t + 1 + hold while its contract had a close on the row before
    (known at that close, when the weights are set)."""
    n, k = pclose.shape
    act = np.zeros((n, k))
    for j, t in evs:
        lo, hi = t + 2, min(n, t + 2 + hold)
        if lo >= n:
            continue
        rows = np.arange(lo, hi)
        act[rows, j] = np.isfinite(pclose[rows - 1, j]).astype(float)
    cnt = act.sum(axis=1)
    w = np.zeros((n, k))
    live = cnt > 0
    w[live] = -act[live] / cnt[live, None]
    w[live, syms.index(BTC)] = 1.0
    return w


def weekend_quiet(days: np.ndarray, pqvol: np.ndarray) -> np.ndarray:
    """Contracts whose median weekend quote volume is under 40% of the weekday median over their whole life on the
    panel (a description only: not point in time)."""
    wd = pd.to_datetime(days.astype(str), format="%Y%m%d").weekday.to_numpy()
    wk = wd >= 5
    out = np.zeros(pqvol.shape[1], dtype=bool)
    with np.errstate(invalid="ignore"):
        for j in range(pqvol.shape[1]):
            v = pqvol[:, j]
            we, wy = v[wk & np.isfinite(v)], v[~wk & np.isfinite(v)]
            if len(we) >= MIN_WEEKEND and len(wy) >= MIN_WEEKEND and np.median(wy) > 0:
                out[j] = np.median(we) < WEEKEND_RATIO * np.median(wy)
    return out


def coins_only(syms: list[str], evs: list[tuple[int, int]], quiet: np.ndarray) -> list[tuple[int, int]]:
    return [(j, t) for j, t in evs if syms[j] not in INDEX and not quiet[j]]


def in_window(days: np.ndarray, evs: list[tuple[int, int]], lo: int, hi: int) -> int:
    return sum(1 for _, t in evs if lo <= days[t] <= hi)


def describe(
    days: np.ndarray, syms: list[str], price: np.ndarray, fund: np.ndarray, w: np.ndarray, evs: list[tuple[int, int]],
    lo: int, hi: int,
) -> dict[str, Any]:  # fmt: skip
    m, net = monthly(days, c14.daily(price, fund, w), lo, hi)
    _, g = monthly(days, c14.daily(price, fund, w, gross=True), lo, hi)
    _, f = monthly(days, -(w * fund).sum(axis=1), lo, hi)
    _, p = monthly(days, (w * price).sum(axis=1), lo, hi)
    pos, neg = np.where(w > 0, w, 0.0), np.where(w < 0, w, 0.0)
    _, lng = monthly(days, c14.daily(price, fund, pos), lo, hi)
    _, sht = monthly(days, c14.daily(price, fund, neg), lo, hi)
    sel = (days >= lo) & (days <= hi)
    held = (w[sel] < 0).sum(axis=1)
    turnover = float(np.abs(np.diff(w, axis=0)).sum(axis=1)[sel[1:]].sum() / max(1, sel.sum()) * 365)
    _, fb = monthly(days, -(pos * fund).sum(axis=1), lo, hi)
    _, fs = monthly(days, -(neg * fund).sum(axis=1), lo, hi)
    return {"before_costs": summarise(m, g), "price_part_ann": float(p.mean() * 12),
            "funding_part_ann": float(f.mean() * 12), "funding_short_side_ann": float(fs.mean() * 12),
            "funding_btc_side_ann": float(fb.mean() * 12), "events_listed_in_window": in_window(days, evs, lo, hi),
            "avg_active_events_when_invested": float(held[held > 0].mean()) if (held > 0).any() else 0.0,
            "share_days_invested": float((held > 0).mean()), "turnover_a_year_gross": turnover,
            "short_side": summarise(m, sht), "btc_side": summarise(m, lng),
            "after_tax_30pct_positive_months": summarise(m, c14.after_tax(net))}  # fmt: skip


def data_check(days: np.ndarray, syms: list[str], pclose: np.ndarray, evs: list[tuple[int, int]]) -> dict[str, Any]:
    sel = (days >= FIT[0]) & (days <= FIT[1])
    btc = float(np.isfinite(pclose[sel, syms.index(BTC)]).mean())
    first = first_close(pclose)
    n_fit = in_window(days, evs, *FIT)
    return {"events_fit": n_fit, "events_test": in_window(days, evs, *TEST), "events_all": len(evs),
            "contracts_on_first_day": int((first == 0).sum()), "renames_by_scale": [syms[j] for j in
            np.where(renamed(syms, first))[0]], "excluded_by_name": int(c6.excluded(syms).sum()),
            "share_fit_days_btc_close": btc, "passes": bool(n_fit >= MIN_EVENTS and btc >= 0.99)}  # fmt: skip


def load() -> tuple[np.ndarray, list[str], np.ndarray, np.ndarray, np.ndarray]:
    days, syms, pclose, pqvol = c12.perp_panel()
    z = np.load(c12.UM / "funding.npz")
    paid, _, _ = c12.funding_arrays(days, syms, z["sym"], z["time"], z["rate"])
    return days, syms, pclose, pqvol, paid


def line(name: str, s: dict[str, Any], d: dict[str, Any]) -> str:
    return (f"{name} {s['ann_return']:.3f} t {s['t_nw']:.2f} sh {s['sharpe']:.2f} {s['years_up']}/{s['years']} "
            f"gross {d['before_costs']['ann_return']:.3f} price {d['price_part_ann']:.3f} "
            f"fund {d['funding_part_ann']:.3f} short {d['short_side']['ann_return']:.3f} "
            f"btc {d['btc_side']['ann_return']:.3f} active {d['avg_active_events_when_invested']:.1f} "
            f"inv {d['share_days_invested']:.2f}")  # fmt: skip


def run(stage: str) -> None:
    days, syms, pclose, pqvol, paid = load()
    evs = events(syms, pclose)
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(days, syms, pclose, evs)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print(res)
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    price, fund = c14.legs(pclose, paid)
    coin_evs = coins_only(syms, evs, weekend_quiet(days, pqvol))
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for hold in GRID:
            name = f"D{hold}"
            w = books(syms, pclose, evs, hold)
            m, r = monthly(days, c14.daily(price, fund, w), *FIT)
            s = summarise(m, r)
            d = describe(days, syms, price, fund, w, evs, *FIT)
            wc = books(syms, pclose, coin_evs, hold)
            mc, rc = monthly(days, c14.daily(price, fund, wc), *FIT)
            out["grid"][name] = {**s, **d, "coins_only_not_judged": summarise(mc, rc), "qualifies": qualifies(s)}
            print(line(name, s, d), out["grid"][name]["qualifies"])
        ok = [k for k, v in out["grid"].items() if v["qualifies"]]
        out["frozen"] = max(ok, key=lambda k: out["grid"][k]["sharpe"]) if ok else None
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print("frozen", out["frozen"])
        return
    name = json.loads((OUT / "fit.json").read_text())["frozen"]
    if name is None:
        raise SystemExit("nothing qualified on the fit; no test")
    hold = int(name[1:])
    w = books(syms, pclose, evs, hold)
    m, r = monthly(days, c14.daily(price, fund, w), *TEST)
    _, r15 = monthly(days, c14.daily(price, fund, w, scale=1.5), *TEST)
    _, r2 = monthly(days, c14.daily(price, fund, w, scale=2.0), *TEST)
    wc = books(syms, pclose, coin_evs, hold)
    mc, rc = monthly(days, c14.daily(price, fund, wc), *TEST)
    half = len(m) // 2
    res = {"idea": "new_perp_short", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, 0.05 / CRYPTO_N), "costs_x2": summarise(m, r2),
           "first_half": summarise(m[:half], r[:half]), "second_half": summarise(m[half:], r[half:]),
           **describe(days, syms, price, fund, w, evs, *TEST), "coins_only_not_judged": summarise(mc, rc),
           "coins_only_events_listed": in_window(days, coin_evs, *TEST)}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_new_perp_short.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(name, f"{res['ann_return']:.3f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f}",
          f"boot {res['p_bootstrap']:.4f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
