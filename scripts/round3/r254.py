"""Round 254: switching to an ETF that trades cheap against others tracking the same thing (docs/round254_plan.md),
idea 344.

Usage: python r254.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
import ohlc250
import pandas as pd
import r250
from pit import judge
from r3common import ROOT, save, summarise

OUT254 = ROOT / "results" / "round254"
N_TESTS254 = 344  # 343 tests to round 253, 1 idea here
ALPHA254 = 0.05 / N_TESTS254
FIT254 = (201001, 202012)
TEST254 = (202101, 202611)
LEADERS = ("NIFTYBEES", "JUNIORBEES", "BANKBEES", "GOLDBEES")
GRID = (0.005, 0.010)
CORR_MIN, CORR_WIN, PRESENT = 0.98, 120, 110
VALUE_MIN, VALUE_WIN, MED_WIN, MAX_HOLD = 2.5e6, 60, 60, 20
STAMP, STT, EXCH, SEBI, BROKER, GST = 0.00015, 0.00001, 0.0000297, 0.000001, 0.0001, 0.18
SLIP_LEADER, SLIP_MEMBER = 0.0002, 0.0010


def side(slip: float, buy: bool, scale: float = 1.0) -> float:
    fees = (EXCH + SEBI + BROKER) * (1 + GST)
    return scale * ((STAMP if buy else STT) + fees + slip)


def switch_cost(scale: float = 1.0) -> float:
    """Sell one and buy the other, one of them a leader and one a member."""
    return side(SLIP_LEADER, False, scale) + side(SLIP_MEMBER, True, scale)


def panel() -> dict[str, Any]:
    z = ohlc250.load()
    c, p, v = (z[k].astype(np.float64) for k in ("close", "prev", "value"))
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.log(c / p)
    lr = np.where(np.abs(lr) > 0.4, np.nan, lr)
    return {"dates": z["dates"], "symbols": z["symbols"], "lr": lr, "close": c, "value": v}


def families(pn: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """leader -> {"col": leader column, "member": T x S bool, "corr": T x S correlation}."""
    syms = list(pn["symbols"])
    lr = pd.DataFrame(pn["lr"])
    have = pd.DataFrame(np.isfinite(pn["close"])).rolling(CORR_WIN, min_periods=1).sum().to_numpy()
    med = pd.DataFrame(pn["value"]).rolling(VALUE_WIN, min_periods=VALUE_WIN // 2).median().to_numpy()
    base = (have >= PRESENT) & (med >= VALUE_MIN)
    cand = np.nonzero(base.any(axis=0))[0]
    out = {}
    corrs = {}
    for name in LEADERS:
        jl = syms.index(name)
        cc = np.full(pn["lr"].shape, np.nan)
        sub = lr.iloc[:, cand]
        cc[:, cand] = sub.rolling(CORR_WIN, min_periods=PRESENT - 10).corr(lr.iloc[:, jl]).to_numpy()
        cc[:, jl] = np.nan
        corrs[name] = cc
    stack = np.stack([np.nan_to_num(corrs[n], nan=-1.0) for n in LEADERS])
    best = stack.argmax(axis=0)
    for k, name in enumerate(LEADERS):
        jl = syms.index(name)
        mem = base & (np.nan_to_num(corrs[name], nan=-1.0) >= CORR_MIN) & (best == k)
        mem[:, [syms.index(x) for x in LEADERS]] = False
        out[name] = {"col": jl, "member": mem}
    return out


def zscores(pn: dict[str, Any], jl: int, cols: np.ndarray) -> np.ndarray:
    """T x len(cols): D less its 60-day median, D the summed log-return gap against the leader."""
    lr = pn["lr"]
    gap = lr[:, cols] - lr[:, [jl]]
    d = np.cumsum(np.nan_to_num(gap), axis=0)
    d = np.where(np.isfinite(pn["close"][:, cols]), d, np.nan)
    med = pd.DataFrame(d).rolling(MED_WIN, min_periods=MED_WIN // 2).median().to_numpy()
    out: np.ndarray = d - med
    return out


def sleeve(pn: dict[str, Any], fam: dict[str, Any], theta: float, scale: float = 1.0,
           gross: bool = False) -> np.ndarray:  # fmt: skip
    """Daily return of one family's sleeve against its leader, after costs."""
    jl, mem = fam["col"], fam["member"]
    cols = np.nonzero(mem.any(axis=0))[0]
    T = len(pn["dates"])
    out = np.zeros(T)
    if len(cols) == 0:
        return out
    z = zscores(pn, jl, cols)
    m = mem[:, cols]
    lr = pn["lr"]
    sc = 0.0 if gross else switch_cost(scale)
    held, since, pending = -1, 0, None  # held: index into cols, -1 = leader
    for t in range(T):
        # returns over (t-1, t] for what was held at t-1's close
        if held >= 0:
            a, b = lr[t, cols[held]], lr[t, jl]
            out[t] += (np.expm1(a) if np.isfinite(a) else 0.0) - (np.expm1(b) if np.isfinite(b) else 0.0)
            since += 1
        # act at t's close on the decision made at t-1's close
        if pending is not None:
            out[t] -= sc
            held, since = pending, 0
            pending = None
        # decide at t's close, to trade at t+1's close
        if held < 0:
            zt = np.where(m[t], z[t], np.nan)
            if np.isfinite(zt).any() and np.nanmin(zt) <= -theta:
                pending = int(np.nanargmin(zt))
        elif not m[t, held] or (np.isfinite(z[t, held]) and z[t, held] >= 0) or since >= MAX_HOLD:
            pending = -1
    return out


def book(pn: dict[str, Any], fams: dict[str, dict[str, Any]], theta: float, scale: float = 1.0,
         gross: bool = False) -> np.ndarray:  # fmt: skip
    rs, live = [], []
    for name in LEADERS:
        rs.append(sleeve(pn, fams[name], theta, scale, gross))
        alive = np.cumsum(fams[name]["member"].any(axis=1)) > 0  # a sleeve exists from its first member on
        live.append(alive)
    r, a = np.array(rs), np.array(live)
    n = a.sum(axis=0)
    out: np.ndarray = np.where(n > 0, (r * a).sum(axis=0) / np.maximum(n, 1), 0.0)
    return out


def qualifies(s: dict[str, Any]) -> bool:
    return bool(s["t_nw"] >= 2.0 and s["years_up"] * 2 > s["years"])


def main(stage: str) -> None:
    OUT254.mkdir(parents=True, exist_ok=True)
    pn = panel()
    fams = families(pn)
    d = pn["dates"]
    fit = (d // 100 >= FIT254[0]) & (d // 100 <= FIT254[1])
    if stage == "check":
        cnt = np.sum([fams[n]["member"].any(axis=1).astype(int) for n in LEADERS], axis=0)
        res: dict[str, Any] = {"share_days_two_families": float((cnt[fit] >= 2).mean())}
        syms = pn["symbols"]
        for n in LEADERS:
            mem = fams[n]["member"]
            res[n] = {"days_with_member": float(mem[fit].any(axis=1).mean()),
                      "members_ever": sorted(str(s) for s in syms[mem.any(axis=0)])}  # fmt: skip
        res["ok"] = res["share_days_two_families"] >= 0.9
        save(OUT254 / "data_check.json", res)
        print(json.dumps({k: (v if k in ("ok", "share_days_two_families") else v["days_with_member"])
                          for k, v in res.items()}, indent=1))  # fmt: skip
        return
    if not json.loads((OUT254 / "data_check.json").read_text())["ok"]:
        raise SystemExit("data check failed")
    if stage in ("fit", "gross"):
        rows = []
        for th in GRID:
            s = summarise(*r250.monthly(d, book(pn, fams, th, gross=stage == "gross"), *FIT254))
            rows.append({"theta": th, **s, "qualifies": qualifies(s)})
            print(stage, th, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], flush=True)
        if stage == "gross":
            save(OUT254 / "gross.json", [{"theta": r["theta"], "ann_return_before_costs": r["ann_return"],
                                          "t_nw": r["t_nw"]} for r in rows])  # fmt: skip
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT254 / "fit.json", {"grid": rows})
        save(OUT254 / "frozen.json", {"theta": None if best is None else best["theta"]})
        print("frozen", None if best is None else best["theta"])
    elif stage == "test":
        th = json.loads((OUT254 / "frozen.json").read_text())["theta"]
        if th is None:
            raise SystemExit("nothing frozen")
        m, x = r250.monthly(d, book(pn, fams, th), *TEST254)
        _, x15 = r250.monthly(d, book(pn, fams, th, 1.5), *TEST254)
        v = judge(m, x, x15, ALPHA254)
        save(OUT254 / "test.json", {"theta": th, **v})
        print({k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
