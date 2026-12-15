"""Download and extract Nasdaq's public TotalView-ITCH 5.0 sample files.

Nasdaq publishes full-day ITCH 5.0 captures at https://emi.nasdaq.com/ITCH/.
The files are large (the 30 Jul 2019 main-market file is about 3.7 GB
compressed), so the download is resumable and the md5 is checked against the
published checksum when one is available. Raw data is never committed.

    python -m tickforge.data fetch   --date 07302019 --out data/
    python -m tickforge.data extract --date 07302019 --out data/ --symbols AAPL MSFT
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

from .core import parse_itch, write_events

BASE = "https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/"
DEFAULT_DATE = "07302019"
DEFAULT_SYMBOLS = ("AAPL", "MSFT", "INTC", "CSCO")


def file_name(date: str) -> str:
    return f"{date}.NASDAQ_ITCH50.gz"


def md5sum(path: Path, chunk: int = 1 << 24) -> str:
    h = hashlib.md5(usedforsecurity=False)  # integrity check against the published sum
    with path.open("rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def _published_md5(url: str) -> str | None:
    for suffix in (".md5sum", ".md5"):
        try:
            with urllib.request.urlopen(url + suffix, timeout=30) as r:  # noqa: S310 (fixed https host)
                text = str(r.read().decode("ascii", "replace")).strip()
                if text:
                    return str(text.split()[0].lower())
        except OSError:
            continue
    return None


def fetch(date: str, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    name = file_name(date)
    url = BASE + name
    dest = out / name
    part = dest.with_suffix(dest.suffix + ".part")
    if dest.exists():
        print(f"{dest} already present")
    else:
        have = part.stat().st_size if part.exists() else 0
        req = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})  # noqa: S310
        with urllib.request.urlopen(req, timeout=60) as r, part.open("ab" if have else "wb") as f:  # noqa: S310
            total = have + int(r.headers.get("Content-Length", 0))
            done = have
            while block := r.read(1 << 22):
                f.write(block)
                done += len(block)
                print(f"\r{name}: {done / 1e9:.2f} / {total / 1e9:.2f} GB", end="", file=sys.stderr)
        print(file=sys.stderr)
        part.rename(dest)
    expected = _published_md5(url)
    actual = md5sum(dest)
    meta = {"url": url, "md5": actual, "published_md5": expected, "bytes": dest.stat().st_size}
    (out / f"{date}.fetch.json").write_text(json.dumps(meta, indent=2))
    if expected is not None and expected != actual:
        raise RuntimeError(f"md5 mismatch for {dest}: expected {expected}, got {actual}")
    print(f"md5 {actual} ({'matches published' if expected else 'no published checksum found'})")
    return dest


def extract(date: str, out: Path, symbols: list[str]) -> dict[str, int]:
    src = out / file_name(date)
    events, meta = parse_itch(src, symbols)
    counts: dict[str, int] = {}
    for sym, ev in events.items():
        write_events(out / f"{date}_{sym}.tfev", ev)
        counts[sym] = len(ev)
    (out / f"{date}.extract.json").write_text(json.dumps({"meta": meta, "events": counts}, indent=2))
    return counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tickforge.data")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("fetch", "extract", "all"):
        p = sub.add_parser(name)
        p.add_argument("--date", default=DEFAULT_DATE)
        p.add_argument("--out", type=Path, default=Path("data"))
        p.add_argument("--symbols", nargs="+", default=list(DEFAULT_SYMBOLS))
    a = ap.parse_args(argv)
    if a.cmd in ("fetch", "all"):
        fetch(a.date, a.out)
    if a.cmd in ("extract", "all"):
        for sym, n in extract(a.date, a.out, a.symbols).items():
            print(f"{sym}: {n:,} events")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
