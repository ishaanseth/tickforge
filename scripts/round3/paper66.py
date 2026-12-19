"""Paper record for round 66's frozen 52-week-high rule (docs/paper62.md, "Round 66's rule").

Round 66's 52-week-high rule on stock futures was the only one fitted on eleven years that made money on 2021 to
November 2026 (12.7% a year beyond the market, p 0.061), short of the bar. This keeps its forward record from
January 2027, with no money in, on the files paper62.py downloads (from November 2025 here, for the year of share
returns the score needs), with round 10's book and round 66's frozen 10 stocks a side and fit beta, unchanged.

Writes paper/round66/ledger.csv, summary.json, README.md and orders/YYYYMMDD.json (on each expiry day: the futures
to buy and sell at the next day's close).

Usage: python paper66.py update | daily | replay
"""

from __future__ import annotations

import csv
import io
import json
import math
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import paper62
import r8
import r10
from r3common import ROOT, save, summarise
from r7 import _date
from r10 import Ctx10, contract, price
from r66 import IDEAS66, OUT66

OUT_P = ROOT / "paper" / "round66"
FROM = 20251101
PAPER_START = 202701
ORDERS_FROM = 20261218


def nifty_closes(path: Path) -> dict[int, float]:
    """Nifty index futures by expiry (yyyymmdd) -> close (settlement price if no close), from one F&O file."""
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        rows = list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8", "replace"))))
    out: dict[int, float] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get("INSTRUMENT") == "FUTIDX" and g.get("SYMBOL") == "NIFTY":
            e, cl, st = g["EXPIRY_DT"], g["CLOSE"], g["SETTLE_PR"]
        elif g.get("FinInstrmTp") == "IDF" and g.get("TckrSymb") == "NIFTY":
            e, cl, st = g["XpryDt"], g["ClsPric"], g["SttlmPric"]
        else:
            continue
        px = r10._num(cl) or r10._num(st)
        if px > 0:
            out[_date(e)] = px
    return out


def market(days: np.ndarray, data_dir: Path) -> np.ndarray:
    """Each day's return of the Nifty future that was nearest on the day before (zero where unknown)."""
    closes = [nifty_closes(data_dir / "fo" / f"{d}.zip") for d in days.tolist()]
    out = np.zeros(len(days))
    for i in range(1, len(days)):
        later = [e for e in closes[i - 1] if e > int(days[i - 1])]
        if later:
            e = min(later)
            if e in closes[i]:
                out[i] = closes[i][e] / closes[i - 1][e] - 1.0
    return out


def lots(path: Path) -> dict[str, dict[int, float]]:
    """Stock futures' lot sizes by symbol and expiry, from a file in NSE's newer format (empty for older files)."""
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        rows = list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8", "replace"))))
    out: dict[str, dict[int, float]] = {}
    for r in rows:
        g = {k.strip(): (v or "").strip() for k, v in r.items() if k is not None}
        if g.get("FinInstrmTp") == "STF" and g.get("NewBrdLotQty"):
            out.setdefault(g["TckrSymb"], {})[_date(g["XpryDt"])] = r10._num(g["NewBrdLotQty"])
    return out


def share_returns(days: np.ndarray, data_dir: Path) -> dict[str, np.ndarray]:
    """paper62's share returns, with bonus issues and splits taken out: where a stock future's lot size for the same
    expiry changes from one day to the next, NSE has adjusted it for a corporate action, so the share's return that
    day is scaled by the lot ratio before round 8's 40% rule is applied."""
    lot = [lots(data_dir / "fo" / f"{d}.zip") for d in days.tolist()]
    out: dict[str, np.ndarray] = {}
    for i, d in enumerate(days.tolist()):
        rows = r8.read_cm(int(d), data_dir)
        for row in rows or []:
            if row.series not in r8.SERIES:
                continue
            raw = row.close / row.prev
            if i > 0 and row.symbol in lot[i] and row.symbol in lot[i - 1]:
                common = set(lot[i][row.symbol]) & set(lot[i - 1][row.symbol])
                if common:
                    e = min(common)
                    a, b = lot[i][row.symbol][e], lot[i - 1][row.symbol][e]
                    if a > 0 and b > 0 and a != b:
                        raw *= a / b
            r = float(r8.clean_returns(np.array([raw]), np.array([1.0]))[0])
            x = out.setdefault(row.symbol, np.full(len(days), np.nan))
            if not math.isfinite(x[i]) or row.series == "EQ":
                x[i] = r
    for x in out.values():
        x[0] = np.nan
    return out


def context(data_dir: Path, first: int = FROM, last: int = 99999999) -> Ctx10:
    c = paper62.context(data_dir, first, last)
    return Ctx10(c.days, c.fut, c.opt, share_returns(c.days, data_dir), market(c.days, data_dir))


def rule() -> dict[str, Any]:
    out: dict[str, Any] = json.loads((OUT66 / "near_high" / "frozen.json").read_text())["near_high"]
    return out


def monthly(c: Ctx10) -> tuple[np.ndarray, np.ndarray]:
    """Each finished period's return beyond the market, as round 66 measured it."""
    rl = rule()
    ps = r10.periods10(c)
    moves = r10.stock_moves(c, ps)
    r = r10.run10(c, ps, moves, IDEAS66["near_high"], {"n": int(rl["n"])})
    return r.months, r.net - float(rl["beta"]) * r.mkt


def orders(c: Ctx10) -> dict[str, Any]:
    """On an expiry day, the futures to buy and sell at the next day's close; empty on any other day."""
    i = len(c.days) - 1
    if i not in c.expiries:
        return {}
    e = paper62.next_expiry_of(c, i)
    if e is None:
        return {}
    n = int(rule()["n"])
    h = r10.Here(c, i, e)
    cand = []
    for sym in sorted(c.fut[i]):
        v = IDEAS66["near_high"].score(h, sym, {"n": n})
        if math.isfinite(v) and math.isfinite(price(contract(c.fut[i][sym], e))):
            cand.append((v, sym))
    if len(cand) < 4 * n:
        return {}
    cand.sort(key=lambda x: (-x[0], x[1]))
    return {"as_of": int(c.days[i]), "buy": [s for _, s in cand[:n]], "sell": [s for _, s in cand[-n:]],
            "hedge": f"buy Nifty futures worth {-float(rule()['beta']):.2f} times one side",
            "trade": f"at the next trading day's close, held to the {e} expiry's close"}  # fmt: skip


def update(data_dir: Path = paper62.DATA_P, out_dir: Path = OUT_P) -> dict[str, Any]:
    c = context(data_dir)
    months, x = monthly(c)
    keep = months >= PAPER_START
    months, x = months[keep], x[keep]
    out_dir.mkdir(parents=True, exist_ok=True)
    growth = np.cumprod(1.0 + x) if len(x) else np.zeros(0)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["month", "beyond_market", "growth"])
    for m, v, g in zip(months.tolist(), x.tolist(), growth.tolist(), strict=True):
        w.writerow([m, f"{v:.6f}", f"{g:.6f}"])
    (out_dir / "ledger.csv").write_text(buf.getvalue())
    as_of = int(c.days[-1]) if len(c.days) else 0
    summary: dict[str, Any] = {"as_of": as_of, "months": len(x), "first_month": PAPER_START}
    if len(x):
        summary.update({"total_return": float(growth[-1] - 1.0), "months_up": int((x > 0).sum()),
                        "mean_month": float(x.mean())})  # fmt: skip
        if len(x) >= 2:
            s = summarise(months, x)
            summary.update({k: s[k] for k in ("ann_return", "sharpe", "p_one_sided")})
    save(out_dir / "summary.json", summary)
    lines = [
        "# Round 66 paper record: the 52-week high",
        "",
        "Written by `scripts/round3/paper66.py`; do not edit by hand. No money is traded. Round 66's frozen rule "
        "(round 10's book of stock futures, the 10 shares nearest their 52-week high against the 10 furthest, from "
        "the close after each monthly expiry) is judged beyond the market with its frozen fit beta. On 2021 to "
        "November 2026 it earned 12.7% a year that way, p 0.061, short of the bar.",
        "",
        f"Data through {as_of}. Months finished: {len(x)}.",
        "",
    ]
    if len(x):
        lines += ["| Month | Beyond the market |", "|---|---:|"]
        lines += [f"| {m} | {paper62.pct(v)} |" for m, v in zip(months.tolist(), x.tolist(), strict=True)]
    else:
        lines.append("No month has finished yet.")
    lines += ["", "The trades for each expiry day are in [`orders/`](orders/)."]
    (out_dir / "README.md").write_text("\n".join(lines) + "\n")
    written = []
    for i, d in enumerate(c.days.tolist()):
        path = out_dir / "orders" / f"{d}.json"
        if d < ORDERS_FROM or path.exists():
            continue
        o = orders(_cut(c, i))
        if o:
            path.parent.mkdir(parents=True, exist_ok=True)
            save(path, o)
            written.append(d)
    return {"as_of": as_of, "months": len(x), "orders_written": written}


def _cut(c: Ctx10, i: int) -> Ctx10:
    t = paper62.truncate(c, i)
    return Ctx10(t.days, t.fut, t.opt, t.cash, c.mkt[: i + 1])


def replay(lo: int = 202601, hi: int = 202611) -> dict[str, Any]:
    """This script's way on months round 66's test saw, against round 66's own test series."""
    import tempfile

    from r8 import DATA8
    from r9 import file_for

    test = {int(m): float(v) for m, v in json.loads((OUT66 / "near_high" / "test.json").read_text())["monthly"]}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for kind in ("fo", "cm"):
            (t / kind).mkdir()
        from datetime import datetime, timedelta

        start = datetime.strptime(f"{lo}01", "%Y%m%d").date() - timedelta(days=430)
        first = paper62.ymd(start)
        for d in paper62.weekdays(first, paper62.month_end(hi)):
            for kind, src in (("fo", file_for(d)), ("cm", DATA8 / "cm" / f"{d}.zip")):
                if src is not None and src.exists():
                    (t / kind / f"{d}.zip").symlink_to(src)
        c = context(t, first, paper62.month_end(hi))
        months, x = monthly(c)
    live = {int(m): float(v) for m, v in zip(months, x, strict=True)}
    ms = [m for m in sorted(test) if lo <= m <= hi]
    diff = [live.get(m, math.nan) - test[m] for m in ms]
    return {"months": [lo, hi], "max_abs_diff": float(np.nanmax(np.abs(diff))),
            "missing_live": sum(m not in live for m in ms), "mean_research": float(np.mean([test[m] for m in ms])),
            "mean_live": float(np.nanmean([live.get(m, math.nan) for m in ms])),
            "by_month": {str(m): [round(test[m], 6), round(live.get(m, math.nan), 6)] for m in ms}}  # fmt: skip


def main(stage: str) -> None:
    if stage == "update":
        print(update())
    elif stage == "daily":
        print(paper62.fetch(first=FROM))
        print(update())
    elif stage == "replay":
        res = replay()
        save(ROOT / "results" / "round66" / "paper_replay.json", res)
        print({k: v for k, v in res.items() if k != "by_month"})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
