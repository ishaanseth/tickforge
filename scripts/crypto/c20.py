"""Crypto round C20: quarterly-versus-perpetual calendar spread held to expiry (docs/crypto/C20_plan.md). Short the
quarterly, long the coin's USDT perpetual, when the quarterly's annualised premium over the perpetual beats the
perpetual's trailing 30-day funding by a hurdle. Reuses C19's data, tranche rules and book.

python c20.py check | fit | test
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any

import c1
import c12
import c19
import numpy as np
from c19 import Market, Pos, Slot

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, summarise

OUT = c1.ROOT / "results" / "crypto" / "C20"
FIT, TEST, CRYPTO_N, GRID, COINS = c19.FIT, c19.TEST, 37, (0.0, 0.05, 0.10), c19.COINS
FUT_SIDE = 0.0007  # each side, each leg
LOOK = 30


@dataclass
class Perps:
    close: np.ndarray  # (days x coins) USDT perpetual close
    paid: np.ndarray  # funding settled during each day (what a position held over that day's close-to-close pays)
    trail: np.ndarray  # annualised funding settled in the 30 days before each close
    first_fund: np.ndarray  # first row with a settled funding rate, per coin


def load_perps(mk: Market) -> Perps:
    syms = [c + "USDT" for c in COINS]
    z = np.load(c12.UM / "daily.npz")
    close = np.full((len(mk.days), len(COINS)), np.nan)
    for j, s in enumerate(syms):
        m = z["sym"] == s
        d, c = z["day"][m], z["close"][m]
        ok = (d >= c19.CAL[0]) & (d <= c19.CAL[1])
        close[np.searchsorted(mk.days, d[ok]), j] = c[ok]
    f = np.load(c12.UM / "funding.npz")
    paid, known, count = c12.funding_arrays(mk.days, syms, f["sym"], f["time"], f["rate"])
    first = np.array([int(np.argmax(count[:, j] > 0)) if (count[:, j] > 0).any() else len(mk.days)
                      for j in range(len(COINS))])  # fmt: skip
    return Perps(close, paid, c12.trailing(known), first)


def chosen(mk: Market) -> dict[str, list[str]]:
    """Per coin, one contract per expiry: the USDT-margined quarterly where listed, otherwise the coin-margined one."""
    out: dict[str, list[str]] = {c: [] for c in COINS}
    um = {(c19.coin_of(s), c19.expiry(s)): s for s in c19.contracts(mk, "um")}
    for s in c19.contracts(mk, "cm"):
        out[c19.coin_of(s)].append(um.get((c19.coin_of(s), c19.expiry(s)), s))
    have = {x for v in out.values() for x in v}
    for s in um.values():
        if s not in have:
            out[c19.coin_of(s)].append(s)
    return out


def is_um(sym: str) -> bool:
    return "USDT_" in sym


def slots(mk: Market, pp: Perps) -> dict[int, list[Slot]]:
    def ok(coin: str, t: int) -> bool:
        j = COINS.index(coin)
        return bool(
            np.isfinite(pp.close[t, j]) and np.isfinite(pp.close[t + 1, j]) and pp.first_fund[j] <= t - LOOK + 1
        )

    out = c19.tranches(mk, chosen(mk), ok)
    for ss in out.values():
        for s in ss:
            s.x = s.x - 1  # closed at the last daily close before delivery
    return out


def signal(mk: Market, pp: Perps, sl: Slot) -> float:
    j = COINS.index(sl.coin)
    f, p = mk.daily[sl.sym][sl.t], pp.close[sl.t, j]
    return float((f / p - 1.0) * 365.0 / c19.days_left(mk, sl.t, sl.exp) - pp.trail[sl.t, j])


def legs(mk: Market, pp: Perps, sl: Slot) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Per dollar, on rows e .. x: perpetual price leg, funding paid (cumulative), quarterly leg. None if no entry."""
    j = COINS.index(sl.coin)
    p = c19.ffill(pp.close[:, j])
    f = c19.ffill(mk.daily[sl.sym])
    p0, f0 = pp.close[sl.e, j], mk.daily[sl.sym][sl.e]
    if not (np.isfinite(p0) and np.isfinite(f0)):
        return None
    r = np.arange(sl.e, sl.x + 1)
    perp = p[r] / p0 - 1.0
    fund = np.zeros(len(r))
    fund[1:] = np.cumsum(pp.paid[r[1:], j] * p[r[1:] - 1] / p0)
    if is_um(sl.sym):
        q = 1.0 - f[r] / f0
    else:
        i = c19.ffill(mk.daily["IDX_" + sl.coin + "USD"])
        q = i[r] * (1.0 / f[r] - 1.0 / f0)
    return perp, fund, q


def positions(mk: Market, pp: Perps, h: float, only: str | None = None) -> list[Pos]:
    out = []
    for ss in slots(mk, pp).values():
        for sl in ss:
            if only is not None:
                if sl.coin != only:
                    continue
                sl = Slot(sl.coin, sl.sym, sl.exp, sl.t, sl.e, sl.x, 1)
            s = signal(mk, pp, sl)
            if not np.isfinite(s) or s <= h:
                continue
            lg = legs(mk, pp, sl)
            if lg is None:
                continue
            perp, fund, q = lg
            g = 1.0 + perp - fund + q
            out_cost = FUT_SIDE * ((1.0 + perp[-1]) + (1.0 - q[-1]))  # each leg's value when closed
            out.append(Pos(sl, np.asarray(g, dtype=np.float64), 2 * FUT_SIDE, out_cost / g[-1],
                           float(1.0 + perp[-1]), tds_in=1.0))  # fmt: skip
    return out


def parts(mk: Market, pp: Perps, pos: list[Pos], lo: int, hi: int) -> dict[str, Any]:
    sel = [p for p in pos if lo <= mk.days[p.slot.e] <= hi]
    if not sel:
        return {"positions_usdt_quarterly": 0, "positions_coin_margined": 0}
    basis, fund, sig = [], [], []
    for p in sel:
        lg = legs(mk, pp, p.slot)
        assert lg is not None
        basis.append(float(lg[0][-1] + lg[2][-1]))
        fund.append(float(-lg[1][-1]))
        sig.append(signal(mk, pp, p.slot))
    final = [float(p.net()[-1] - 1.0) for p in sel]
    return {"positions_usdt_quarterly": sum(is_um(p.slot.sym) for p in sel),
            "positions_coin_margined": sum(not is_um(p.slot.sym) for p in sel),
            "mean_basis_part_per_position": float(np.mean(basis)),
            "mean_funding_part_per_position": float(np.mean(fund)),
            "mean_signal_at_entry": float(np.mean(sig)),
            "mean_realised_return_per_position_net": float(np.mean(final)),
            "worst_position_net": float(np.min(final))}  # fmt: skip


def data_check(mk: Market, pp: Perps) -> dict[str, Any]:
    ss = [s for v in slots(mk, pp).values() for s in v if FIT[0] <= mk.days[s.e] <= FIT[1]]
    clean = []
    for s in ss:
        j = COINS.index(s.coin)
        need = [s.sym] + ([] if is_um(s.sym) else ["IDX_" + s.coin + "USD"])
        share = c19.clean_share(mk, need, s.t, s.x)
        share = min(share, float(np.isfinite(pp.close[s.t : s.x + 1, j]).mean()))
        if share >= 0.95:
            clean.append(s)
    exp_fit = [x for v in chosen(mk).values() for x in v if FIT[0] <= c19.expiry(x) <= FIT[1]]
    gaps = {x: c19.settle_gap(mk, x) for x in exp_fit}
    within = [x for x, g in gaps.items() if np.isfinite(g) and g <= 0.005]
    share = len(within) / len(gaps) if gaps else 0.0
    return {"fit_positions_possible": len(ss), "fit_positions_clean": len(clean),
            "fit_positions_usdt_quarterly": sum(is_um(s.sym) for s in ss),
            "tranches_in_fit": sorted({s.exp for s in ss}),
            "contracts_expiring_in_fit": len(gaps), "settlement_within_0.5pct": len(within),
            "share_settlement_within_0.5pct": share,
            "settlement_gap_max": float(np.nanmax(list(gaps.values()))) if gaps else None,
            "settlement_failures": {x: g for x, g in gaps.items() if not (np.isfinite(g) and g <= 0.005)},
            "passes": bool(len(clean) >= 8 and share >= 0.9)}  # fmt: skip


def run(stage: str) -> None:
    mk = c19.load_market()
    pp = load_perps(mk)
    n = len(mk.days)
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        res = data_check(mk, pp)
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print({k: v for k, v in res.items() if k != "tranches_in_fit"})
        return
    if not json.loads((OUT / "data_check.json").read_text())["passes"]:
        raise SystemExit("data check failed")
    if stage == "fit":
        out: dict[str, Any] = {"fit": list(FIT), "grid": {}}
        for h in GRID:
            name = f"h{round(h * 100)}"
            pos = positions(mk, pp, h)
            o = {**c19.stats(mk, pos, *FIT), **parts(mk, pp, pos, *FIT)}
            o["bitcoin_only"] = summarise(*monthly(mk.days, c19.book(n, positions(mk, pp, h, only="BTC")), *FIT))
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
    pos = positions(mk, pp, h)
    m, r = monthly(mk.days, c19.book(n, pos), *TEST)
    _, r15 = monthly(mk.days, c19.book(n, pos, scale=1.5), *TEST)
    _, r20 = monthly(mk.days, c19.book(n, pos, scale=2.0), *TEST)
    st = c19.stats(mk, pos, *TEST)
    res = {"idea": "calendar_spread", "setting": name, "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, 0.05 / CRYPTO_N), "costs_x2": summarise(m, r20),
           **{k: st[k] for k in ("before_costs", "after_tax_30pct", "after_tax_30pct_tds_lost", "positions",
                                 "tranches", "share_days_invested", "max_live_tranches")},
           **parts(mk, pp, pos, *TEST), **c19.halves(mk, c19.book(n, pos), *TEST),
           "bitcoin_only": summarise(*monthly(mk.days, c19.book(n, positions(mk, pp, h, "BTC")), *TEST))}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_calendar_spread.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(name, f"{res['ann_return']:.4f} t {res['t_nw']:.2f} p {res['p_one_sided']:.6f}",
          f"boot {res['p_bootstrap']:.5f}", res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
