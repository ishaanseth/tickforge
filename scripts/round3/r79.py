"""Round 79: timing the Nifty from who holds index futures (docs/round79_plan.md), ideas 156 to 158.

156 FII long share against its trailing median, 157 its change over k days, 158 clients' long share read the other
way. Readings from day t's participant file set the Nifty near-future position from the close of t+1 (rule 1).

Usage: python r79.py download | check | fit | gross | test
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import time
from itertools import product
from typing import Any

import numpy as np
import r77
from pit import judge
from r3common import ROOT, save, summarise

DATA79 = ROOT / "data" / "participant"
OUT79 = ROOT / "results" / "round79"
URL79 = "https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{d}.csv"
N_TESTS79 = 158  # 155 tests to round 78, 3 ideas here
ALPHA79 = 0.05 / N_TESTS79
FIRST79 = 20120101
FIT79 = (201204, 202012)
TEST79 = (202101, 202611)
MIN_DAYS = 0.90
MAX_SKIP = 0.10
GRIDS: dict[str, list[dict[str, Any]]] = {
    "fii_level": [{"lookback": lb, "hold": h} for lb, h in product((20, 60), (1, 5))],
    "fii_change": [{"k": k} for k in (1, 5)],
    "client_contra": [{"lookback": lb, "hold": h} for lb, h in product((20, 60), (1, 5))],
}


def _ddmmyyyy(d: int) -> str:
    return f"{d % 100:02d}{d // 100 % 100:02d}{d // 10000}"


def download(days: list[int]) -> dict[str, Any]:
    from paper62 import _get

    DATA79.mkdir(parents=True, exist_ok=True)
    from concurrent.futures import ThreadPoolExecutor

    def one(d: int) -> bool:
        path = DATA79 / f"{d}.csv"
        if path.exists():
            return True
        body = _get(URL79.format(d=_ddmmyyyy(d)))
        time.sleep(0.2)
        if b"Future Index Long" in body[:800]:
            path.write_bytes(body)
            return True
        return False

    with ThreadPoolExecutor(max_workers=4) as pool:
        ok = list(pool.map(one, days))
    missing = [d for d, k in zip(days, ok, strict=True) if not k]
    got = sum(ok)
    md5 = {p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(DATA79.glob("*.csv"))}  # noqa: S324
    OUT79.mkdir(parents=True, exist_ok=True)
    save(OUT79 / "source_md5.json", md5)
    res = {"downloaded": got, "files": len(md5), "missing": len(missing), "missing_days": missing}
    save(OUT79 / "download.json", res)
    return res


def parse79(text: str) -> dict[str, tuple[float, float]]:
    """Participant -> (index futures long, short) in contracts."""
    lines = [x for x in text.splitlines() if x.strip()]
    head = next((i for i, x in enumerate(lines) if "Future Index Long" in x), None)
    if head is None:
        return {}
    rows = csv.reader(io.StringIO("\n".join(lines[head:])))
    cols = [c.strip() for c in next(rows)]
    il, ish = cols.index("Future Index Long"), cols.index("Future Index Short")
    out = {}
    for r in rows:
        if len(r) <= max(il, ish):
            continue
        who = r[0].strip().upper()
        try:
            out[who] = (float(r[il]), float(r[ish]))
        except ValueError:
            continue
    return out


def shares(days: np.ndarray) -> dict[str, np.ndarray]:
    """Each day's long share of index futures for FIIs and clients (NaN without a file)."""
    out = {w: np.full(len(days), np.nan) for w in ("FII", "CLIENT")}
    for i, d in enumerate(days.tolist()):
        path = DATA79 / f"{d}.csv"
        if not path.exists():
            continue
        p = parse79(path.read_text(errors="replace"))
        for w in out:
            if w in p and sum(p[w]) > 0:
                out[w][i] = p[w][0] / sum(p[w])
    return out


def signal(idea: str, cfg: dict[str, Any], sh: dict[str, np.ndarray]) -> tuple[np.ndarray, int]:
    if idea == "fii_change":
        k = int(cfg["k"])
        x = sh["FII"]
        s = np.full(len(x), np.nan)
        s[k:] = np.sign(x[k:] - x[:-k])
        return s, k
    x = sh["FII"] if idea == "fii_level" else sh["CLIENT"]
    med = r77.trailing_median(x, int(cfg["lookback"]))
    s = np.sign(x - med)
    s[~(np.isfinite(x) & np.isfinite(med))] = np.nan
    if idea == "client_contra":
        s = -s
    return s, int(cfg["hold"])


Result79 = tuple[np.ndarray, np.ndarray, np.ndarray, float, float]


def run(leg: r77.Leg, sh: dict[str, np.ndarray], idea: str, cfg: dict[str, Any], lo: int, hi: int,
        scale: float = 1.0, beta: float | None = None) -> Result79:  # fmt: skip
    """(months, beyond the market, raw, beta, share of months skipped)."""
    sig, hold = signal(idea, cfg, sh)
    first = int(np.argmax(leg.days >= FIRST79))
    sig[:first] = np.nan
    pos = r77.positions(sig, hold)
    net = r77.daily_net(leg, pos, scale)
    if beta is None:
        fr, fm = r77.monthly(leg, r77.daily_net(leg, pos, 1.0), *FIT79), r77.market_monthly(leg, *FIT79)
        ks = sorted(fr)
        beta = float(np.polyfit([fm[k] for k in ks], [fr[k] for k in ks], 1)[0])
    r, m = r77.monthly(leg, net, lo, hi), r77.market_monthly(leg, lo, hi)
    ks = sorted(r)
    raw = np.array([r[k] for k in ks])
    beyond = np.array([r[k] - beta * m[k] for k in ks])
    reading = np.zeros(len(sig), dtype=bool)
    reading[first::hold] = True
    return np.array(ks, dtype=np.int64), beyond, raw, beta, r77.skipped(leg, sig, lo, hi, reading)


def main(stage: str) -> None:
    OUT79.mkdir(parents=True, exist_ok=True)
    days, _, legs = r77.load()
    leg = legs["NIFTY"]
    if stage == "download":
        print({k: v for k, v in download([d for d in days if d >= FIRST79]).items() if k != "missing_days"})
        return
    sh = shares(leg.days)
    if stage == "check":
        mo = leg.days // 100
        k = (mo >= FIT79[0]) & (mo <= FIT79[1])
        ok = np.isfinite(sh["FII"][k]) & np.isfinite(sh["CLIENT"][k])
        dc = {"fit_days": int(k.sum()), "with_files": int(ok.sum()), "share": float(ok.mean()),
              "passes_plan_check": bool(ok.mean() >= MIN_DAYS)}  # fmt: skip
        save(OUT79 / "data_check.json", dc)
        print(dc)
        return
    if not json.loads((OUT79 / "data_check.json").read_text())["passes_plan_check"]:
        raise SystemExit("the data check failed, so nothing is fitted")
    if stage in ("fit", "gross"):
        scale = 0.0 if stage == "gross" else 1.0
        fit_out: dict[str, Any] = {}
        frozen: dict[str, Any] = {}
        for idea, grid in GRIDS.items():
            rows = []
            for cfg in grid:
                m, x, _, beta, skip = run(leg, sh, idea, cfg, *FIT79, scale=scale)
                s = summarise(m, x)
                qual = bool(s["t_nw"] >= 2 and s["years_up"] * 2 > s["years"] and skip <= MAX_SKIP)
                rows.append({**cfg, **s, "beta": beta, "skipped": skip, "qualifies": qual,
                             "monthly": r77.pairs(m, x)})  # fmt: skip
                print(idea, cfg, round(s["ann_return"], 4), round(s["t_nw"], 2), s["years_up"], s["years"],
                      round(skip, 3), round(beta, 3))  # fmt: skip
            fit_out[idea] = rows
            best = max((w for w in rows if w["qualifies"]), key=lambda w: w["sharpe"], default=None)
            frozen[idea] = None if best is None else {**{k: best[k] for k in grid[0]}, "beta": best["beta"],
                                                      "sharpe": best["sharpe"], "t_nw": best["t_nw"],
                                                      "ann_return": best["ann_return"]}  # fmt: skip
        if stage == "gross":
            save(OUT79 / "gross.json", {i: [{**{k: w[k] for k in GRIDS[i][0]},
                                             "ann_return_before_costs": w["ann_return"], "t_nw": w["t_nw"]}
                                            for w in rows] for i, rows in fit_out.items()})  # fmt: skip
        else:
            save(OUT79 / "fit.json", fit_out)
            save(OUT79 / "frozen.json", frozen)
            print("frozen", json.dumps(frozen))
    elif stage == "test":
        frozen = json.loads((OUT79 / "frozen.json").read_text())
        res: dict[str, Any] = {}
        for idea, rule in frozen.items():
            if rule is None:
                res[idea] = None
                continue
            cfg = {k: rule[k] for k in GRIDS[idea][0]}
            m, x, raw, _, _ = run(leg, sh, idea, cfg, *TEST79, beta=rule["beta"])
            _, x15, _, _, _ = run(leg, sh, idea, cfg, *TEST79, scale=1.5, beta=rule["beta"])
            v = judge(m, x, x15, ALPHA79)
            split: dict[str, Any] = {"before_beta": summarise(m, raw)["ann_return"]}
            for tag, lo, hi in (("2021_2023", 202101, 202312), ("2024_on", 202401, 202611)):
                mm, xx, *_ = run(leg, sh, idea, cfg, lo, hi, beta=rule["beta"])
                split[tag] = summarise(mm, xx)["ann_return"]
            res[idea] = {"rule": rule, **v, "split": split, "monthly": r77.pairs(m, x)}
            print(idea, {k: v[k] for k in ("ann_return", "sharpe", "p_one_sided", "p_bootstrap", "years_up", "years",
                                           "passes")}, split)  # fmt: skip
        save(OUT79 / "test.json", res)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
