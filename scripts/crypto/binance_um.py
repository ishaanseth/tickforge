"""Funding rates and daily candles for every USDT-margined perpetual in Binance's public monthly files
(data.binance.vision, data/futures/um/monthly/), delisted symbols included.

python binance_um.py list      # writes data/crypto/binance_um/symbols.txt
python binance_um.py fetch     # downloads monthly zips into data/crypto/binance_um/{fundingRate,klines_1d}/SYMBOL/
python binance_um.py build     # writes funding.npz (symbol, time in ms UTC, rate) and daily.npz (day, symbol, close,
                               # quote volume)
"""

from __future__ import annotations

import io
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from binance import _get, listing

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "data" / "crypto" / "binance_um"
BASE = "data/futures/um/monthly/"
URL = "https://data.binance.vision/" + BASE
KINDS = {  # local folder: (remote path inside BASE, file name pattern)
    "fundingRate": ("fundingRate/{s}/", "{s}-fundingRate-{ym}.zip"),
    "klines_1d": ("klines/{s}/1d/", "{s}-1d-{ym}.zip"),
}


def good_symbol(s: str) -> bool:
    """USDT perpetuals only: dated contracts (BTCUSDT_230331) and non-ASCII names are left out."""
    return s.endswith("USDT") and s.isascii() and s.isalnum()


def symbols() -> None:
    pat = r"<Prefix>" + BASE + r"{k}/([^/<]+)/</Prefix>"
    syms = set(listing(BASE + "fundingRate/", pat.format(k="fundingRate")))
    syms |= set(listing(BASE + "klines/", pat.format(k="klines")))
    out = sorted(s for s in syms if good_symbol(s))
    DIR.mkdir(parents=True, exist_ok=True)
    (DIR / "symbols.txt").write_text("\n".join(out) + "\n")
    print(len(out))


def months(job: tuple[str, str]) -> list[str]:
    kind, sym = job
    path, name = KINDS[kind]
    pre = BASE + path.format(s=sym)
    pat = "<Key>" + pre + name.format(s=sym, ym=r"(\d{4}-\d{2})").replace(".", r"\.") + "</Key>"
    return listing(pre, pat)


def _download(job: tuple[str, str, str]) -> bool:
    kind, sym, ym = job
    f = DIR / kind / sym / f"{ym}.zip"
    if f.exists() and f.stat().st_size > 0:
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    path, name = KINDS[kind]
    for _ in range(3):
        try:
            f.write_bytes(_get(URL + path.format(s=sym) + name.format(s=sym, ym=ym)))
            return True
        except OSError:
            continue
    return False


def fetch() -> None:
    syms = (DIR / "symbols.txt").read_text().split()
    pairs = [(k, s) for k in KINDS for s in syms]
    with ThreadPoolExecutor(32) as ex:
        lists = list(ex.map(months, pairs))
        jobs = [(k, s, ym) for (k, s), ms in zip(pairs, lists, strict=True) for ym in ms]
        print(len(jobs), "files", flush=True)
        got = sum(ex.map(_download, jobs))
    print("downloaded", got, flush=True)


def ms(t: int) -> int:
    """Milliseconds from a Binance timestamp that may be in microseconds (files from 2025 on)."""
    return t // 1000 if t > 10**14 else t


def parse_funding(text: str) -> list[tuple[int, float]]:
    """(funding time in ms, rate) from a fundingRate CSV: calc_time, funding_interval_hours, last_funding_rate."""
    out = []
    for line in io.StringIO(text):
        p = line.strip().split(",")
        if len(p) < 2 or not p[0].isdigit():
            continue  # header row
        out.append((ms(int(p[0])), float(p[-1])))
    return out


def parse_klines(text: str) -> list[tuple[int, float, float]]:
    """(YYYYMMDD of the candle's open in UTC, close, quote volume) from a klines CSV."""
    out = []
    for line in io.StringIO(text):
        p = line.strip().split(",")
        if len(p) < 8 or not p[0].isdigit():
            continue
        u = datetime.fromtimestamp(ms(int(p[0])) / 1000, tz=timezone.utc)
        out.append((u.year * 10000 + u.month * 100 + u.day, float(p[4]), float(p[7])))
    return out


def _read(z: Path) -> str:
    with zipfile.ZipFile(z) as zf:
        return zf.read(zf.namelist()[0]).decode()


def build() -> None:
    fs, ft, fr = [], [], []
    for d in sorted((DIR / "fundingRate").iterdir()):
        for z in sorted(d.glob("*.zip")):
            for t, r in parse_funding(_read(z)):
                fs.append(d.name)
                ft.append(t)
                fr.append(r)
    np.savez_compressed(DIR / "funding.npz", sym=np.array(fs), time=np.array(ft, dtype=np.int64),
                        rate=np.array(fr))  # fmt: skip
    print("funding", len(ft), len(set(fs)))
    ds, dd, dc, dv = [], [], [], []
    for d in sorted((DIR / "klines_1d").iterdir()):
        for z in sorted(d.glob("*.zip")):
            for day, c, v in parse_klines(_read(z)):
                ds.append(d.name)
                dd.append(day)
                dc.append(c)
                dv.append(v)
    np.savez_compressed(DIR / "daily.npz", day=np.array(dd, dtype=np.int64), sym=np.array(ds), close=np.array(dc),
                        qvol=np.array(dv))  # fmt: skip
    print("daily", len(dd), len(set(ds)), min(dd), max(dd))


if __name__ == "__main__":
    {"list": symbols, "fetch": fetch, "build": build}[sys.argv[1]]()
