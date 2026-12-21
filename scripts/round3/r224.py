"""Round 224: the skew premium in Bank Nifty options (docs/round224_plan.md), idea 314.

Round 219's rule on Bank Nifty: on round 7's entry days, sell the next monthly Bank Nifty put nearest the index times
(1 - x) and buy the call nearest the index times (1 + x), held to expiry and settled against the Bank Nifty's close,
with round 7's costs; judged beyond the market (the Bank Nifty) with the fit-year beta.

Usage: python r224.py check | fit | gross | test
"""

from __future__ import annotations

import json
import sys
import zipfile
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import r7
from pit import judge
from r3common import ROOT, excess_over_market, save, summarise
from r5common import CARRY, build, parse_ohlc, to_date

OUT224 = ROOT / "results" / "round224"
N_TESTS224 = 314  # 313 tests to round 223, 1 idea here
ALPHA224 = 0.05 / N_TESTS224
FIT224 = (200901, 202012)
TEST224 = (202101, 202611)
MAX_SKIP = 0.10
GRID224 = [{"x": 0.03}, {"x": 0.05}]


@dataclass
class Ctx224:
    entries: list[tuple[int, int]]  # (entry yyyymmdd, Nifty expiry month the period belongs to)
    book: dict[int, list[r7.Opt]]  # entry day -> traded Bank Nifty options
    bank: dict[int, float]  # yyyymmdd -> Bank Nifty close
    scale: float = 1.0


def parse_bank(text: str) -> list[r7.Opt]:
    """Round 7's parser, for Bank Nifty: rename the symbol so that round 7's NIFTY filter keeps these rows."""
    lines = text.splitlines()
    keep = [lines[0]] + [x.replace(",BANKNIFTY,", ",NIFTY,") for x in lines[1:] if ",BANKNIFTY," in x]
    return r7.parse_bhav("\n".join(keep))


def load() -> Ctx224:
    m = build("nifty")
    entries = [(int(m.dates[p.entry]), p.month) for p in r7.periods(m, "after")]
    book: dict[int, list[r7.Opt]] = {}
    for d, _ in entries:
        path = r7.DATA7 / f"{d}.zip"
        if path.exists():
            with zipfile.ZipFile(path) as z:
                name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
                book[d] = parse_bank(z.read(name).decode("utf-8", "replace"))
    bd, _, bc = parse_ohlc(json.loads((ROOT / "data" / "india" / "bank.json").read_text()))
    bank = {int(d): float(c) for d, c in zip(bd, bc, strict=True) if np.isfinite(c)}
    return Ctx224(entries, book, bank)


def risk_reversal(c: Ctx224, entry: int, month: int, x: float) -> tuple[float, float, int] | None:
    """(return per rupee after costs, Bank Nifty return less carry, expiry) or None."""
    opts = c.book.get(entry)
    spot = c.bank.get(entry)
    if not opts or spot is None:
        return None
    ch = r7.chain(opts, month)
    if not ch:
        return None
    settle = c.bank.get(ch[0].expiry)
    if settle is None:
        return None
    put, call = r7.nearest(ch, "PE", spot * (1 - x)), r7.nearest(ch, "CE", spot * (1 + x))
    if put is None or call is None or put.strike >= spot or call.strike <= spot:
        return None
    v = r7.legs_pnl([(put, "sell"), (call, "buy")], settle, c.scale) / spot
    yrs = (to_date(ch[0].expiry) - to_date(entry)).days / 365.0
    return v, settle / spot - 1.0 - CARRY * yrs, ch[0].expiry


def run(c: Ctx224, x: float, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, int, int]:
    months, r, mk, skipped, n = [], [], [], 0, 0
    for entry, month in c.entries:
        if not lo <= month <= hi:
            continue
        n += 1
        got = risk_reversal(c, entry, month, x)
        if got is None:
            skipped += 1
            continue
        months.append(month)
        r.append(got[0])
        mk.append(got[1])
    return np.array(months, dtype=np.int64), np.array(r), np.array(mk), skipped, n


def main(stage: str) -> None:
    OUT224.mkdir(parents=True, exist_ok=True)
    c = load()
    if stage == "check":
        res: dict[str, Any] = {}
        for g in GRID224:
            _, _, _, skipped, n = run(c, g["x"], *FIT224)
            res[f"x{g['x']}"] = {"fit_months": n, "priced_share": 1 - skipped / n}
        res["passes_plan_check"] = all(v["priced_share"] >= 0.9 for v in res.values())
        save(OUT224 / "data_check.json", res)
        print(res)
        return
    if not json.loads((OUT224 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        cc = replace(c, scale=0.0 if stage == "gross" else 1.0)
        rows = []
        for g in GRID224:
            m, r, mk, skipped, n = run(cc, g["x"], *FIT224)
            xb, beta = excess_over_market(m, r, mk)
            s = summarise(m, xb)
            qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skipped / n <= MAX_SKIP)
            monthly = [[int(a), float(b)] for a, b in zip(m, xb, strict=True)]
            rows.append({**g, **s, "beta": beta, "skipped": skipped, "raw_ann_return": float(r.mean() * 12),
                         "qualifies": qual, "monthly": monthly})  # fmt: skip
            print(stage, g, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"], skipped,
                  round(beta, 3), round(float(r.mean() * 12), 4))  # fmt: skip
        if stage == "gross":
            save(OUT224 / "gross.json", rows)
            return
        best = max((r for r in rows if r["qualifies"]), key=lambda r: r["sharpe"], default=None)
        save(OUT224 / "fit.json", {"grid": rows})
        save(OUT224 / "frozen.json", {"bank_skew": None if best is None else
                                      {k: v for k, v in best.items() if k != "monthly"}})  # fmt: skip
        return
    if stage == "test":
        rule = json.loads((OUT224 / "frozen.json").read_text())["bank_skew"]
        if rule is None:
            raise SystemExit("nothing frozen")
        beta, x = float(rule["beta"]), float(rule["x"])
        m, r, mk, _, _ = run(c, x, *TEST224)
        _, r15, _, _, _ = run(replace(c, scale=1.5), x, *TEST224)
        out = {"rule": {"x": x}, "beta": beta, **judge(m, excess_over_market(m, r, mk, beta)[0],
                                                       excess_over_market(m, r15, mk, beta)[0], ALPHA224)}  # fmt: skip
        save(OUT224 / "test.json", out)
        print({k: out[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
