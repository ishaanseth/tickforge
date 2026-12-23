"""Daily candles for every USDT pair in Binance's public monthly files (data.binance.vision), delisted pairs included.

python binance.py list      # writes data/crypto/binance/symbols.txt
python binance.py fetch     # downloads 1d monthly zips into data/crypto/binance/1d/SYMBOL/
python binance.py build     # writes data/crypto/binance/daily.npz (day, symbol, close, quote volume)
"""

from __future__ import annotations

import io
import re
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "crypto" / "binance"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILES = "https://data.binance.vision/data/spot/monthly/klines/{s}/1d/{s}-1d-{ym}.zip"
UA = {"User-Agent": "tickforge-research/1.0"}


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)  # noqa: S310
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310
        return bytes(r.read())


def listing(prefix: str, pattern: str) -> list[str]:
    out: list[str] = []
    marker = ""
    while True:
        x = _get(f"{S3}?delimiter=/&prefix={prefix}" + (f"&marker={marker}" if marker else "")).decode()
        got = re.findall(pattern, x)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in x:
            return out
        nxt = re.findall(r"<NextMarker>([^<]+)</NextMarker>", x)
        marker = nxt[0] if nxt else prefix + got[-1] + "/"


def symbols() -> None:
    syms = listing("data/spot/monthly/klines/", r"<Prefix>data/spot/monthly/klines/([^/<]+)/</Prefix>")
    usdt = sorted(s for s in syms if s.endswith("USDT") and s.isascii() and s.isalnum())
    DIR.mkdir(parents=True, exist_ok=True)
    (DIR / "symbols.txt").write_text("\n".join(usdt) + "\n")
    print(len(usdt))


def months(sym: str) -> list[str]:
    pat = rf"<Key>data/spot/monthly/klines/{sym}/1d/{sym}-1d-(\d{{4}}-\d{{2}}).zip</Key>"
    return listing(f"data/spot/monthly/klines/{sym}/1d/", pat)


def _download(job: tuple[str, str]) -> bool:
    sym, ym = job
    f = DIR / "1d" / sym / f"{ym}.zip"
    if f.exists() and f.stat().st_size > 0:
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(3):
        try:
            f.write_bytes(_get(FILES.format(s=sym, ym=ym)))
            return True
        except OSError:
            continue
    return False


def fetch() -> None:
    syms = (DIR / "symbols.txt").read_text().split()
    with ThreadPoolExecutor(32) as ex:
        lists = list(ex.map(months, syms))
        jobs = [(s, ym) for s, ms in zip(syms, lists, strict=True) for ym in ms]
        print(len(jobs), "files", flush=True)
        got = sum(ex.map(_download, jobs))
    print("downloaded", got, flush=True)


def build() -> None:
    rows: list[tuple[int, str, float, float]] = []
    for d in sorted((DIR / "1d").iterdir()):
        for z in sorted(d.glob("*.zip")):
            with zipfile.ZipFile(z) as zf:
                text = zf.read(zf.namelist()[0]).decode()
            for line in io.StringIO(text):
                p = line.strip().split(",")
                if not p or not p[0].isdigit():
                    continue
                t = int(p[0])
                t = t // 1000 if t > 10**14 else t  # files from 2025 use microseconds
                u = datetime.fromtimestamp(t / 1000, tz=timezone.utc)
                rows.append((u.year * 10000 + u.month * 100 + u.day, d.name, float(p[4]), float(p[7])))
    day = np.array([r[0] for r in rows], dtype=np.int64)
    sym = np.array([r[1] for r in rows])
    np.savez_compressed(DIR / "daily.npz", day=day, sym=sym, close=np.array([r[2] for r in rows]),
                        qvol=np.array([r[3] for r in rows]))  # fmt: skip
    print(len(rows), len(np.unique(sym)), day.min(), day.max())


if __name__ == "__main__":
    {"list": symbols, "fetch": fetch, "build": build}[sys.argv[1]]()
