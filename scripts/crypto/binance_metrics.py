"""Hourly open interest and hourly closes of USDT perpetuals from Binance's public files (data.binance.vision):
data/futures/um/daily/metrics/ (5-minute rows, reduced here to one value an hour) and monthly 1h klines.

Used by c18.py, which says which symbols and days it needs. Everything lands in data/crypto/binance_um/.
"""

from __future__ import annotations

import io
import json
import re
import zipfile
from calendar import timegm
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from binance import S3, _get, listing
from binance_um import DIR, ms

DAILY = "data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip"
MONTHLY = "data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"
URL = "https://data.binance.vision/"
STARTS = DIR / "metrics_start.json"
WORKERS = 96
STALE_S = 600  # an hour's open interest is the latest row stamped less than 10 minutes before it, or on it


def _read(raw: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        return zf.read(zf.namelist()[0]).decode()


def _try(path: str) -> str | None:
    for _ in range(4):
        try:
            return _read(_get(URL + path))
        except (OSError, zipfile.BadZipFile) as e:
            if "404" in str(e):
                return None
    return None


def first_day(sym: str) -> str | None:
    """Date of the symbol's first metrics file (YYYY-MM-DD), None if it has none."""
    pre = f"data/futures/um/daily/metrics/{sym}/"
    x = _get(f"{S3}?prefix={pre}&max-keys=2").decode()
    m = re.search(rf"{sym}-metrics-(\d{{4}}-\d{{2}}-\d{{2}})\.zip", x)
    return m.group(1) if m else None


def starts(syms: list[str]) -> dict[str, int]:
    """First metrics day of each symbol as YYYYMMDD, cached."""
    if not STARTS.exists():
        with ThreadPoolExecutor(32) as ex:
            got = list(ex.map(first_day, syms))
        STARTS.write_text(json.dumps({s: int(d.replace("-", "")) for s, d in zip(syms, got, strict=True) if d}))
    return {k: int(v) for k, v in json.loads(STARTS.read_text()).items()}


def parse_metrics(text: str) -> list[tuple[int, float]]:
    """(seconds UTC, open interest in coins) per row; rows without a positive number are left out."""
    out = []
    for line in io.StringIO(text):
        p = line.strip().split(",")
        if len(p) < 3 or p[0] == "create_time":
            continue
        try:
            t = ms(int(p[0])) // 1000 if p[0].isdigit() else timegm(datetime.fromisoformat(p[0]).timetuple())
            v = float(p[2])
        except ValueError:
            continue
        if v > 0:
            out.append((t, v))
    return out


def to_hours(rows: list[tuple[int, float]]) -> dict[int, float]:
    """{hour since the epoch: open interest on its latest row, stamped in (hour - 10 minutes, hour]}."""
    best: dict[int, tuple[int, float]] = {}
    for t, v in rows:
        h = -(-t // 3600)
        if h * 3600 - t < STALE_S and (h not in best or t >= best[h][0]):
            best[h] = (t, v)
    return {h: v for h, (_, v) in best.items()}


def fetch_oi(spans: dict[str, tuple[int, int]]) -> None:
    """Open interest for each symbol over its span of days (YYYYMMDD, inclusive) -> oi_1h/SYMBOL.npz."""
    out = DIR / "oi_1h"
    out.mkdir(parents=True, exist_ok=True)

    def days(a: int, b: int) -> list[str]:
        d0, d1 = (date(x // 10000, x // 100 % 100, x % 100) for x in (a, b))
        return [(d0 + timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]

    todo = [s for s in spans if not (out / f"{s}.npz").exists()]
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = {s: [ex.submit(_try, DAILY.format(s=s, d=d)) for d in days(*spans[s])] for s in todo}
        for i, s in enumerate(todo):
            texts = [f.result() for f in futs.pop(s)]
            rows = [r for x in texts if x is not None for r in parse_metrics(x)]
            hrs = to_hours(rows)
            hh = np.array(sorted(hrs), dtype=np.int64)
            np.savez_compressed(out / f"{s}.npz", hour=hh, oi=np.array([hrs[int(h)] for h in hh]),
                                files=np.array([len(texts), sum(x is not None for x in texts)]))  # fmt: skip
            print(i + 1, len(todo), s, len(texts), sum(x is not None for x in texts), flush=True)


def fetch_closes(syms: list[str]) -> None:
    """Hourly closes over each symbol's whole life -> close_1h/SYMBOL.npz (hour = the end of the candle)."""
    out = DIR / "close_1h"
    out.mkdir(parents=True, exist_ok=True)
    todo = [s for s in syms if not (out / f"{s}.npz").exists()]

    def one(s: str) -> None:
        pre = f"data/futures/um/monthly/klines/{s}/1h/"
        months = listing(pre, rf"<Key>{pre}{s}-1h-(\d{{4}}-\d{{2}})\.zip</Key>")
        rows = []
        for ym in months:
            for line in io.StringIO(_try(MONTHLY.format(s=s, ym=ym)) or ""):
                p = line.split(",")
                if p[0].isdigit():
                    rows.append((ms(int(p[0])) // 3_600_000 + 1, float(p[4])))
        rows.sort()
        np.savez_compressed(out / f"{s}.npz", hour=np.array([r[0] for r in rows], dtype=np.int64),
                            close=np.array([r[1] for r in rows]))  # fmt: skip

    with ThreadPoolExecutor(32) as ex:
        list(ex.map(one, todo))
    print("closes", len(todo), flush=True)


def load(kind: str, sym: str, h0: int, n: int, root: Path = DIR) -> np.ndarray:
    """One symbol's hourly series ('oi' or 'close') on the grid h0 .. h0 + n - 1; NaN where absent."""
    z = np.load(root / f"{kind}_1h" / f"{sym}.npz")
    out = np.full(n, np.nan)
    i = z["hour"] - h0
    ok = (i >= 0) & (i < n)
    out[i[ok]] = z[kind][ok]
    return out


def hour_of(day: int) -> int:
    """Hours since the epoch at 00:00 UTC of a YYYYMMDD day."""
    d = datetime(day // 10000, day // 100 % 100, day % 100, tzinfo=timezone.utc)
    return int(d.timestamp()) // 3600
