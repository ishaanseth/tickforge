"""Per-stock minute arrays of the nearest stock futures (F1), 2017 to February 2023, for rounds 267 onward.

Reads the public minute-bar repository of round 261 (MINUTE_SRC) and writes data/minute267/SYMBOL.npz.
"""

import glob
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

SRC = os.environ.get("MINUTE_SRC", "minute-src")
ROOT = Path(__file__).resolve().parents[2]
OUT = str(ROOT / "data" / "minute267")
SKIP = {"NIFTY_F1", "BANKNIFTY_F1"}


def one(job: tuple[str, list[str]]) -> tuple[str, int]:
    sym, paths = job
    rows: dict[tuple[int, int], tuple[float, float, float, float, float]] = {}
    for path in paths:
        with open(path) as f:
            for line in f:
                p = line.strip().split(",")
                if len(p) < 7:
                    continue
                try:
                    hh, mm = p[2].split(":")
                    key = (int(p[1]), int(hh) * 100 + int(mm))
                    rows[key] = (float(p[3]), float(p[4]), float(p[5]), float(p[6]), float(p[7]) if len(p) > 7 else 0.0)
                except ValueError:
                    continue
    keys = sorted(rows)
    if not keys:
        return sym, 0
    v = np.array([rows[k] for k in keys])
    np.savez_compressed(
        f"{OUT}/{sym}.npz",
        day=np.array([k[0] for k in keys], dtype=np.int64),
        hhmm=np.array([k[1] for k in keys], dtype=np.int32),
        o=v[:, 0],
        h=v[:, 1],
        l=v[:, 2],
        c=v[:, 3],
        v=v[:, 4],
    )
    return sym, len(keys)


def main() -> None:
    by: dict[str, list[str]] = defaultdict(list)
    for y in range(2017, 2024):
        for f in glob.glob(f"{SRC}/{y}/**/*_F1.txt", recursive=True):
            s = os.path.basename(f)[:-4]
            if s not in SKIP:
                by[s].append(f)
    print(len(by), "symbols", flush=True)
    with ProcessPoolExecutor(4) as ex:
        n = sum(1 for _ in ex.map(one, sorted(by.items())))
    print("done", n, flush=True)


if __name__ == "__main__":
    main()
