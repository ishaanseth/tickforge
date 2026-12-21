"""Daily share-file fields for round 185, cached in data/india/lim185.npz."""

from __future__ import annotations

import csv
import io
import zipfile

import numpy as np
from r3common import ROOT

CM185 = ROOT / "data" / "nsecm" / "cm"
CACHE185 = ROOT / "data" / "india" / "lim185.npz"
OLD = ("SYMBOL", "SERIES", "HIGH", "LOW", "CLOSE", "PREVCLOSE", "TOTTRDVAL")
NEW = ("TckrSymb", "SctySrs", "HghPric", "LwPric", "ClsPric", "PrvsClsgPric", "TtlTrfVal")


def parse(text: str) -> dict[str, tuple[float, float, float, float, float]]:
    """Symbol -> (high, low, close, previous close, rupees traded) for EQ rows."""
    rows = csv.reader(io.StringIO(text))
    head = [h.strip() for h in next(rows, [])]
    f = OLD if "SERIES" in head else NEW if "SctySrs" in head else None
    if f is None:
        raise ValueError("unknown share-file format")
    ix = [head.index(k) for k in f]
    out = {}
    for r in rows:
        if len(r) <= max(ix) or r[ix[1]].strip() != "EQ":
            continue
        try:
            vals = tuple(float(r[i]) for i in ix[2:])
        except ValueError:
            continue
        out[r[ix[0]].strip()] = vals
    return out  # type: ignore[return-value]


def load() -> dict[str, np.ndarray]:
    """days, symbol, ret, value, up (locked upper close), down (locked lower close) as day-by-share arrays."""
    if CACHE185.exists():
        with np.load(CACHE185, allow_pickle=False) as z:
            return {k: z[k] for k in z.files}
    files = sorted(CM185.glob("*.zip"))
    per_day = []
    for p in files:
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            per_day.append(parse(z.read(name).decode("utf-8", "replace")))
    isins = sorted({k for d in per_day for k in d})
    col = {k: j for j, k in enumerate(isins)}
    shape = (len(files), len(isins))
    ret = np.full(shape, np.nan, np.float32)
    value = np.zeros(shape, np.float32)
    up = np.zeros(shape, bool)
    down = np.zeros(shape, bool)
    for i, d in enumerate(per_day):
        for k, (hi, lo, cl, pc, val) in d.items():
            if pc <= 0 or cl <= 0:
                continue
            j = col[k]
            r = cl / pc - 1.0
            ret[i, j] = r
            value[i, j] = val
            up[i, j] = locked(r, cl, hi, 1.0)
            down[i, j] = locked(r, cl, lo, -1.0)
    out = {"days": np.array([int(p.stem) for p in files]), "symbol": np.array(isins), "ret": ret, "value": value,
           "up": up, "down": down}  # fmt: skip
    CACHE185.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE185, **out)  # type: ignore[arg-type]
    return out


BANDS = (0.02, 0.05, 0.10, 0.20)
TOL = 0.0025


def locked(r: float, close: float, extreme: float, sign: float) -> bool:
    """Close at the day's high (sign +1) or low (sign -1) with a move within TOL of a price band."""
    if abs(close - extreme) > 1e-9 or sign * r < 0.019:
        return False
    return any(abs(sign * r - b) <= TOL for b in BANDS)
