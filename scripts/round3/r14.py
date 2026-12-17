"""Round 14: Nifty futures traded on NSE's participant-wise open interest (docs/round14_plan.md).

Each evening NSE publishes the index-futures open interest held long and short by clients, proprietary
desks, domestic institutions and foreign investors. Three ideas trade round 5's Nifty future weekly on it:
follow the foreign investors' net share, follow the change in their net contracts, and go against
clients' net share.

Usage: python r14.py download [first yyyymmdd to try, to resume] | check | fit | test
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
from r3common import ROOT, Point, qualifies, save, summarise
from r5common import Mkt, beyond_market, build, close_to_close, hold_between, to_date, week_ends

DATA14 = ROOT / "data" / "nseoi"
OUT14 = ROOT / "results" / "round14"
URL = "https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{dmy}.csv"
N_TESTS14 = 74  # 71 tests in rounds 1 to 13 and the fund test, 3 ideas here
ALPHA14 = 0.05 / N_TESTS14
FIT_END14 = 20181231
TEST14 = 20190101
MIN_COVER = 0.95
MIN_FIT_YEARS = 4
FIRST_TRY = 20080101
GROUPS = ("Client", "DII", "FII", "Pro")


# ------------------------------------------------------------------ the files


def parse14(text: str) -> dict[str, tuple[float, float]]:
    """{group: (index futures long, index futures short)} from one participant OI file."""
    rows = list(csv.reader(io.StringIO(text)))
    head = next((i for i, r in enumerate(rows) if any("Future Index Long" in c for c in r)), None)
    if head is None:
        return {}
    cols = [c.strip() for c in rows[head]]
    il, is_ = cols.index("Future Index Long"), cols.index("Future Index Short")
    out = {}
    for r in rows[head + 1 :]:
        if not r:
            continue
        name = r[0].strip()
        for g in GROUPS:
            if name.lower() == g.lower():
                out[g] = (float(r[il].replace(",", "").strip()), float(r[is_].replace(",", "").strip()))
    return out


def file_path(d: int, data_dir: Path = DATA14) -> Path:
    return data_dir / f"{d}.csv"


def download(nifty: Mkt, data_dir: Path = DATA14, start: int = FIRST_TRY) -> None:
    import urllib.error
    import urllib.request

    data_dir.mkdir(parents=True, exist_ok=True)

    def get(url: str) -> bytes | None:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"})  # noqa: S310
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
                    body: bytes = resp.read()
                    return body
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
            except (urllib.error.URLError, TimeoutError):
                pass
            time.sleep(2.0 * (attempt + 1))
        return None

    got = 0
    for d in nifty.dates:
        d = int(d)
        if d < start or file_path(d, data_dir).exists():
            continue
        body = get(URL.format(dmy=to_date(d).strftime("%d%m%Y")))
        if body is not None and b"Future Index Long" in body:
            file_path(d, data_dir).write_bytes(body)
            got += 1
        time.sleep(0.15)
    files = sorted(data_dir.glob("*.csv"))
    md5 = {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in files}  # noqa: S324
    save(OUT14 / "source_md5.json", md5)
    print(f"{got} new files, {len(files)} in all")


@dataclass
class Book14:
    days: np.ndarray  # file dates, ascending
    long: dict[str, np.ndarray]
    short: dict[str, np.ndarray]

    def share(self, g: str) -> np.ndarray:
        tot = self.long[g] + self.short[g]
        out: np.ndarray = np.where(tot > 0, (self.long[g] - self.short[g]) / np.where(tot > 0, tot, 1.0), np.nan)
        return out

    def net(self, g: str) -> np.ndarray:
        out: np.ndarray = self.long[g] - self.short[g]
        return out


def load14(data_dir: Path = DATA14) -> Book14:
    days, rows = [], []
    for f in sorted(data_dir.glob("*.csv")):
        got = parse14(f.read_text(errors="replace"))
        if all(g in got for g in GROUPS):
            days.append(int(f.stem))
            rows.append(got)
    return Book14(
        np.array(days, dtype=np.int64),
        {g: np.array([r[g][0] for r in rows], dtype=np.float64) for g in GROUPS},
        {g: np.array([r[g][1] for r in rows], dtype=np.float64) for g in GROUPS},
    )


# ------------------------------------------------------------------ signals and ideas


def before(b: Book14, day: int) -> int:
    """Index of the newest file dated strictly before day, or -1."""
    return int(np.searchsorted(b.days, day, side="left")) - 1


def vs_median(x: np.ndarray, j: int, n: int) -> float:
    """x[j] less the median of the n values before it; NaN without n of them."""
    if j - n < 0 or not np.isfinite(x[j]):
        return float("nan")
    past = x[j - n : j]
    past = past[np.isfinite(past)]
    return float(x[j] - np.median(past)) if len(past) == n else float("nan")


def change(x: np.ndarray, j: int, n: int) -> float:
    return float(x[j] - x[j - n]) if j - n >= 0 else float("nan")


def size(sig: float, mode: str, flip: bool) -> float:
    if not np.isfinite(sig):
        return float("nan")
    s = -sig if flip else sig
    if s > 0:
        return 1.0
    if s < 0:
        return -1.0 if mode == "long_short" else 0.0
    return 0.0


def signal(b: Book14, idea: str, j: int, q: Point) -> float:
    if j < 0:
        return float("nan")
    if idea == "follow_fii":
        return vs_median(b.share("FII"), j, int(q["lookback"]))
    if idea == "fii_change":
        return change(b.net("FII"), j, int(q["window"]))
    if idea == "against_clients":
        return vs_median(b.share("Client"), j, int(q["lookback"]))
    raise KeyError(idea)


def positions(m: Mkt, b: Book14, idea: str, q: Point) -> np.ndarray:
    reb = week_ends(m.dates)
    flip = idea == "against_clients"
    sizes = np.array([size(signal(b, idea, before(b, int(m.dates[i])), q), str(q["mode"]), flip) for i in reb])
    return hold_between(m, reb, sizes)


def daily14(m: Mkt, b: Book14, idea: str, q: Point) -> np.ndarray:
    return close_to_close(m, positions(m, b, idea, q))


def grid14(**axes: tuple[object, ...]) -> list[Point]:
    from itertools import product

    keys = list(axes)
    return [dict(zip(keys, v, strict=True)) for v in product(*axes.values())]


MODES = ("long_short", "long_flat")
IDEAS14: dict[str, list[Point]] = {
    "follow_fii": grid14(lookback=(60, 250), mode=MODES),
    "fii_change": grid14(window=(5, 20), mode=MODES),
    "against_clients": grid14(lookback=(60, 250), mode=MODES),
}
LABELS14 = {
    "follow_fii": "72. Follow the foreign funds",
    "fii_change": "73. Follow the foreign funds' change",
    "against_clients": "74. Against the retail crowd (mine)",
}


# ------------------------------------------------------------------ check, fit and test


def fit_start(m: Mkt, b: Book14) -> int:
    return int(max(int(b.days[0]), int(m.dates[0])))


def cover(m: Mkt, b: Book14, lo: int, hi: int) -> float:
    sel = m.dates[(m.dates >= lo) & (m.dates <= hi)]
    return float(np.isin(sel, b.days).mean()) if len(sel) else 0.0


def check14(m: Mkt, b: Book14) -> dict[str, Any]:
    lo, hi = fit_start(m, b), int(m.dates[-1])
    years = (to_date(FIT_END14) - to_date(lo)).days / 365.25
    fit_cover, test_cover = cover(m, b, lo, FIT_END14), cover(m, b, TEST14, hi)
    return {
        "files": len(b.days),
        "first_file": int(b.days[0]),
        "last_file": int(b.days[-1]),
        "fit": [lo, FIT_END14],
        "fit_years": years,
        "fit_cover": fit_cover,
        "test_cover": test_cover,
        "passes_plan_check": bool(fit_cover >= MIN_COVER and test_cover >= MIN_COVER and years >= MIN_FIT_YEARS),
    }


def fit14(name: str, m: Mkt, b: Book14) -> dict[str, Any]:
    lo = fit_start(m, b)
    rows = []
    for q in IDEAS14[name]:
        months, x, beta = beyond_market(m, daily14(m, b, name, q), lo, FIT_END14)
        s = summarise(months, x)
        rows.append({**q, **s, "beta": beta, "qualifies": qualifies(s)})
    good = [r for r in rows if r["qualifies"]]
    frozen = max(good, key=lambda r: r["sharpe"]) if good else None
    return {"idea": name, "fit": [lo, FIT_END14], "grid_points": len(rows), "qualifying": len(good),
            "frozen": frozen, "grid": rows}  # fmt: skip


def passes14(s: dict[str, Any]) -> bool:
    return bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA14)


def test14(name: str, rule: dict[str, Any], m: Mkt, b: Book14) -> dict[str, Any]:
    q = {k: rule[k] for k in rule["params"]}
    hi = int(m.dates[-1])

    def run(mm: Mkt, lo: int = TEST14, top: int = hi) -> dict[str, Any]:
        months, x, _ = beyond_market(mm, daily14(mm, b, name, q), lo, top, rule["beta"])
        return {**summarise(months, x), "monthly": [[int(a), float(v)] for a, v in zip(months, x, strict=True)]}

    main = run(m)
    keep = ("ann_return", "sharpe", "p_one_sided", "years_up", "years")
    checks = {
        "double_costs": run(replace(m, cost_scale=2.0)),
        "carry_3pct": run(replace(m, carry=0.03)),
        "carry_7pct": run(replace(m, carry=0.07)),
        "2019_2022": run(m, TEST14, 20221231),
        "2023_on": run(m, 20230101, hi),
    }
    return {"idea": name, "rule": q, "beta": rule["beta"], "test": [TEST14, hi], **main, "bar": ALPHA14,
            "passes": passes14(main), "checks": {k: {x: v[x] for x in keep} for k, v in checks.items()}}  # fmt: skip


def main(stage: str) -> None:
    OUT14.mkdir(parents=True, exist_ok=True)
    m = build("nifty")
    if stage == "download":
        download(m, start=int(sys.argv[2]) if len(sys.argv) > 2 else FIRST_TRY)
        return
    b = load14()
    if stage == "check":
        out = check14(m, b)
        save(OUT14 / "data_check.json", out)
        print(json.dumps(out, indent=1))
    elif stage == "fit":
        frozen = {}
        for name in IDEAS14:
            res = fit14(name, m, b)
            save(OUT14 / f"{name}_fit.json", res)
            fz = res["frozen"]
            keys = list(IDEAS14[name][0])
            frozen[name] = None if fz is None else {"params": keys, **{k: fz[k] for k in keys}, "beta": fz["beta"],
                                                    "sharpe": fz["sharpe"], "t_nw": fz["t_nw"],
                                                    "ann_return": fz["ann_return"]}  # fmt: skip
            print(name, res["qualifying"], "of", res["grid_points"], "qualify;", frozen[name])
        save(OUT14 / "frozen.json", frozen)
    elif stage == "test":
        frozen = json.loads((OUT14 / "frozen.json").read_text())
        for name, rule in frozen.items():
            if rule is None:
                continue
            res = test14(name, rule, m, b)
            save(OUT14 / f"{name}_test.json", res)
            print(name, {k: res[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
