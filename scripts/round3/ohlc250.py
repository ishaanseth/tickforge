"""Daily open, high, low, close panel of NSE's EQ-series shares from the share files in data/nsecm/cm.

Built once for rounds 250 on (docs/round250_plan.md) and cached in data/india/ohlc250.npz. Shares are keyed by
symbol. Every field is as NSE's file printed it that day: nothing later is used, so the panel is point in time.

Usage: python ohlc250.py build
"""

from __future__ import annotations

import csv
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
from r3common import ROOT

CM = ROOT / "data" / "nsecm" / "cm"
CACHE250 = ROOT / "data" / "india" / "ohlc250.npz"
FIELDS = ("open", "high", "low", "close", "prev", "value", "trades")


def parse(path: Path) -> dict[str, tuple[float, ...]]:
    """symbol -> (open, high, low, close, prevclose, rupees traded, trades) for the EQ series of one day's file."""
    with zipfile.ZipFile(path) as z:
        name = z.namelist()[0]
        text = z.read(name).decode("utf-8", "replace")
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows)]
    ix = {h: i for i, h in enumerate(head)}
    new = "TckrSymb" in ix
    if new:
        keys = ("TckrSymb", "SctySrs", "OpnPric", "HghPric", "LwPric", "ClsPric", "PrvsClsgPric", "TtlTrfVal",
                "TtlNbOfTxsExctd")  # fmt: skip
    else:
        keys = ("SYMBOL", "SERIES", "OPEN", "HIGH", "LOW", "CLOSE", "PREVCLOSE", "TOTTRDVAL", "TOTALTRADES")
    out: dict[str, tuple[float, ...]] = {}
    for r in rows:
        if len(r) < len(head) - 1:
            continue
        if r[ix[keys[1]]].strip() != "EQ":
            continue
        try:
            vals = [float(r[ix[k]]) for k in keys[2:8]]
        except ValueError:
            continue
        tr = keys[8]
        trades = float(r[ix[tr]]) if tr in ix and r[ix[tr]].strip() not in ("", "-") else np.nan
        out[r[ix[keys[0]]].strip()] = (*vals, trades)
    return out


def build() -> None:
    files = sorted(CM.glob("*.zip"))
    days = [int(f.stem) for f in files]
    per = [parse(f) for f in files]
    syms = sorted({s for d in per for s in d})
    col = {s: i for i, s in enumerate(syms)}
    arr = np.full((len(FIELDS), len(days), len(syms)), np.nan, dtype=np.float32)
    for t, d in enumerate(per):
        for s, v in d.items():
            arr[:, t, col[s]] = v
    CACHE250.parent.mkdir(parents=True, exist_ok=True)
    fields = {f: arr[i] for i, f in enumerate(FIELDS)}
    np.savez_compressed(CACHE250, dates=np.array(days), symbols=np.array(syms), **fields)
    print(len(days), "days", len(syms), "symbols", days[0], days[-1])


def load() -> dict[str, np.ndarray]:
    z = np.load(CACHE250)
    return {k: z[k] for k in z.files}


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    else:
        raise SystemExit(__doc__)
