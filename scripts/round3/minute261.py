"""One-minute bars of the Nifty and Bank Nifty (index and near-month future) from the public repository
github.com/aeron7/nifty-banknifty-intraday-data (commit 906fc23), which its README offers for backtesting.

The repository is read from a local clone (MINUTE_SRC) and is not copied into tickforge. Every file named NIFTY.txt,
NIFTY_F1.txt, BANKNIFTY.txt or BANKNIFTY_F1.txt is read; each line is symbol, yyyymmdd, HH:MM, open, high, low,
close[, volume, open interest] (volume 0 when missing). Duplicate minutes keep the first line read.
Kept as data/minute261/<NAME>.npz.

Usage: python minute261.py build
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from r3common import ROOT

MINUTE_SRC = Path(os.environ.get("MINUTE_SRC", "/home/user/aeron7/nifty-banknifty-intraday-data"))
OUT = ROOT / "data" / "minute261"
NAMES = ("NIFTY", "NIFTY_F1", "BANKNIFTY", "BANKNIFTY_F1")


def read_file(path: Path) -> list[tuple[int, int, float, float, float, float, float]]:
    out = []
    for line in path.read_text(errors="replace").splitlines():
        p = line.strip().split(",")
        if len(p) < 7:
            continue
        try:
            d = int(p[1])
            hh, mm = p[2].split(":")[:2]
            t = int(hh) * 100 + int(mm)
            o, h, low, c = (float(x) for x in p[3:7])
            v = float(p[7]) if len(p) > 7 and p[7].strip() else 0.0
        except ValueError:
            continue
        if 19000101 < d < 21000101 and 900 <= t <= 1530 and min(o, h, low, c) > 0:
            out.append((d, t, o, h, low, c, v))
    return out


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(
        p for p in MINUTE_SRC.rglob("*.txt") if p.name in {f"{n}.txt" for n in NAMES} and ".git" not in p.parts
    )
    for name in NAMES:
        rows: dict[tuple[int, int], tuple[float, float, float, float, float]] = {}
        for f in (p for p in files if p.name == f"{name}.txt"):
            for d, t, o, h, low, c, v in read_file(f):
                rows.setdefault((d, t), (o, h, low, c, v))
        keys = sorted(rows)
        arr = np.array([rows[k] for k in keys])
        cols = {"o": arr[:, 0], "h": arr[:, 1], "l": arr[:, 2], "c": arr[:, 3], "v": arr[:, 4]}
        np.savez_compressed(
            OUT / f"{name}.npz",
            day=np.array([k[0] for k in keys]),
            hhmm=np.array([k[1] for k in keys]),
            **cols,  # type: ignore[arg-type]
        )
        days = np.unique([k[0] for k in keys])
        print(name, len(keys), "bars", len(days), "days", days[0], days[-1])


def load(name: str) -> dict[str, np.ndarray]:
    z = np.load(OUT / f"{name}.npz")
    return {k: z[k] for k in z.files}


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    else:
        raise SystemExit(__doc__)
