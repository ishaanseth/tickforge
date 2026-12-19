"""Round 86: oil and the dollar as leading signs for the Nifty (docs/round86_plan.md), ideas 168 and 169.

Short the Nifty near future after Brent crude (168) or the US dollar index (169) rose over the last 20 US trading days
before the Indian day, long after it fell; read every H days and traded at the next close (METHOD rule 1).

Usage: python r86.py download | check | fit | gross | test
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise
from r5common import CHART_URL, parse_ohlc

DATA86 = ROOT / "data" / "macro86"
OUT86 = ROOT / "results" / "round86"
N_TESTS86 = 169  # 167 tests to round 85, 2 ideas here
ALPHA86 = 0.05 / N_TESTS86
TICKERS86 = {"oil": "BZ=F", "dollar": "DX-Y.NYB"}
LOOKBACK = 20
FIT86 = (201002, 202012)
TEST86 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
GRID86 = [{"hold": h} for h in (5, 20)]


def download() -> dict[str, str]:
    import urllib.parse
    import urllib.request

    DATA86.mkdir(parents=True, exist_ok=True)
    now = int(time.time())
    for name, t in TICKERS86.items():
        url = CHART_URL.format(t=urllib.parse.quote(t), now=now)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            (DATA86 / f"{name}.json").write_bytes(resp.read())
    md5 = {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(DATA86.glob("*.json"))}  # noqa: S324
    OUT86.mkdir(parents=True, exist_ok=True)
    save(OUT86 / "source_md5.json", md5)
    return md5


def series(name: str) -> tuple[np.ndarray, np.ndarray]:
    d, _, c = parse_ohlc(json.loads((DATA86 / f"{name}.json").read_text()))
    ok = np.isfinite(c) & (c > 0)
    return d[ok], c[ok]


def signal(days: np.ndarray, ud: np.ndarray, uc: np.ndarray, lookback: int = LOOKBACK) -> np.ndarray:
    """For each Indian day: -1 if the US series rose over its last `lookback` closes dated before that day, +1 if it
    fell, NaN without enough history."""
    out = np.full(len(days), np.nan)
    for i, d in enumerate(days.tolist()):
        j = int(np.searchsorted(ud, d, side="left")) - 1  # last close dated before day d
        if j - lookback < 0:
            continue
        ch = uc[j] / uc[j - lookback] - 1.0
        out[i] = -float(np.sign(ch))
    return out


def run(leg: r77.Leg, sig: np.ndarray, hold: int, lo: int, hi: int, scale: float = 1.0,
        beta: float | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:  # fmt: skip
    pos = r77.positions(sig, hold)
    net = r77.daily_net(leg, pos, scale)
    if beta is None:
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT86), r77.market_monthly(leg, *FIT86)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, net, lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    reading = np.zeros(len(sig), dtype=bool)
    reading[::hold] = True
    return (np.array(ks, dtype=np.int64), np.array([r[k] - beta * m[k] for k in ks]), np.array([r[k] for k in ks]),
            beta, r77.skipped(leg, sig, lo, hi, reading))  # fmt: skip


def main(stage: str) -> None:
    OUT86.mkdir(parents=True, exist_ok=True)
    if stage == "download":
        print(download())
        return
    _, _, legs = r77.load()
    leg = legs["NIFTY"]
    sigs = {n: signal(leg.days, *series(n)) for n in TICKERS86}
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT86[0]) & (mo <= FIT86[1])
        dc: dict[str, Any] = {n: {"share_with_reading": float(np.isfinite(sigs[n][k]).mean()),
                                  "first": int(series(n)[0][0])} for n in TICKERS86}  # fmt: skip
        dc["passes_plan_check"] = all(v["share_with_reading"] >= MIN_DAYS for v in dc.values())
        save(OUT86 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT86 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        fit_out: dict[str, Any] = {}
        frozen: dict[str, Any] = {}
        for idea in TICKERS86:
            rows = []
            for g in GRID86:
                m, x, _, beta, skip = run(leg, sigs[idea], g["hold"], *FIT86, scale=scale)
                s = summarise(m, x)
                qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
                rows.append({**g, **s, "beta": beta, "skipped": skip, "qualifies": qual, "monthly": r77.pairs(m, x)})
                print(idea, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                      round(skip, 3), round(beta, 3))  # fmt: skip
            fit_out[idea] = rows
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen[idea] = None if best is None else {k: best[k] for k in ("hold", "beta", "sharpe", "t_nw",
                                                                           "ann_return")}  # fmt: skip
        if stage == "gross":
            save(OUT86 / "gross.json", {i: [{"hold": w["hold"], "ann_return_before_costs": w["ann_return"],
                                             "t_nw": w["t_nw"]} for w in rows]
                                        for i, rows in fit_out.items()})  # fmt: skip
            return
        save(OUT86 / "fit.json", fit_out)
        save(OUT86 / "frozen.json", frozen)
        print("frozen", frozen)
    elif stage == "test":
        frozen = json.loads((OUT86 / "frozen.json").read_text())
        res: dict[str, Any] = {}
        for idea, rule in frozen.items():
            if rule is None:
                res[idea] = None
                continue
            h, b = int(rule["hold"]), float(rule["beta"])
            m, x, raw, _, _ = run(leg, sigs[idea], h, *TEST86, beta=b)
            _, x15, _, _, _ = run(leg, sigs[idea], h, *TEST86, scale=1.5, beta=b)
            v = judge(m, x, x15, ALPHA86)
            res[idea] = {"rule": rule, **v, "split": {"before_beta": summarise(m, raw)["ann_return"]},
                         "monthly": r77.pairs(m, x)}  # fmt: skip
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years",
                                           "passes")})  # fmt: skip
        save(OUT86 / "test.json", res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
