"""NSE's daily F&O files back to 2010, so stock-futures rounds can fit on 2010 to 2020 (docs/METHOD.md).

    python longfo.py download    # the missing daily files for January 2010 to April 2016, into data/nsefo/
    python longfo.py check       # how many stock futures and expiry days each year has

`load_long()` builds round 10's context over 2010 to the end of round 9's files, cached in
data/nsefo/stocks_long.pkl and data/nsefo/cash_long.pkl, with round 10's own readers.
"""

from __future__ import annotations

import pickle
import sys
import time

import numpy as np
import r10
from r3common import ROOT, save
from r5common import Mkt, build, market
from r7 import urls
from r9 import DATA9, LAST9, file_for
from r10 import Ctx10

FIRST_LONG = 20100101
CACHE_LONG = DATA9 / "stocks_long.pkl"
OUT_LONG = ROOT / "results" / "longfo"


def days_long(nifty: Mkt) -> list[int]:
    return [int(d) for d in nifty.dates if FIRST_LONG <= d <= LAST9]


def download() -> dict[str, int]:
    from paper62 import _get

    nifty = build("nifty")
    got, missing = 0, []
    for d in days_long(nifty):
        if file_for(d) is not None:
            continue
        for url in urls(d):
            body = _get(url)
            if body[:2] == b"PK":
                (DATA9 / f"{d}.zip").write_bytes(body)
                got += 1
                break
        else:
            missing.append(d)
        time.sleep(0.2)
    res = {"downloaded": got, "missing": len(missing)}
    OUT_LONG.mkdir(parents=True, exist_ok=True)
    save(OUT_LONG / "download.json", {**res, "missing_days": missing})
    return res


def load_long() -> Ctx10:
    nifty = build("nifty")
    days = np.array([d for d in days_long(nifty) if file_for(d) is not None])
    if CACHE_LONG.exists():
        cdays, fut, opt = pickle.loads(CACHE_LONG.read_bytes())  # noqa: S301 - written by this script from NSE's files
        assert np.array_equal(cdays, days), "the long cache is out of date; delete it"
    else:
        fut, opt = [], {}
        for i, d in enumerate(days.tolist()):
            path = file_for(d)
            assert path is not None
            f, o = r10.read10(path, d)
            fut.append(f)
            if o:
                opt[i] = o
            if i % 250 == 0:
                print(f"read {d}", file=sys.stderr)
        CACHE_LONG.write_bytes(pickle.dumps((days, fut, opt)))
    cache = DATA9 / "cash_long.pkl"
    fno = {s for day in fut for s in day}
    if cache.exists():
        cash = pickle.loads(cache.read_bytes())  # noqa: S301 - written by this script
    else:
        saved = DATA9 / "cash10.pkl"
        moved = DATA9 / "cash10.pkl.keep"
        if saved.exists():
            saved.rename(moved)  # cash_by_symbol caches to cash10.pkl; keep round 10's own copy aside
        try:
            cash = r10.cash_by_symbol(days, fno)
            (DATA9 / "cash10.pkl").rename(cache)
        finally:
            if moved.exists():
                moved.rename(saved)
    mkt = r10.spans(days, nifty.dates, np.nan_to_num(market(nifty)))
    return Ctx10(days, fut, opt, cash, np.nan_to_num(mkt))


def check() -> dict[str, object]:
    c = load_long()
    years = c.days // 10000
    out: dict[str, object] = {}
    for y in np.unique(years).tolist():
        idx = np.flatnonzero(years == y)
        out[str(y)] = {"days": len(idx), "expiries": sum(1 for i in c.expiries if years[i] == y),
                       "stock_futures_median": float(np.median([len(c.fut[i]) for i in idx]))}  # fmt: skip
    save(OUT_LONG / "data_check.json", out)
    return out


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage == "download":
        print(download())
    elif stage == "check":
        print(check())
    else:
        raise SystemExit(__doc__)
