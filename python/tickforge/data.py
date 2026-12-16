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
STUDY_DATES = ("07302019", "08302019")  # fit day, held-out test day
# Five more sample days, used only once, as the untouched test of the frozen
# market-making rules (scripts/strategy_search.py test).
STRATEGY_TEST_DATES = ("10302019", "12302019", "01302020", "01302019", "03272019")

# Nasdaq publishes no checksum next to these files. These are the sizes and md5
# sums of the copies this repo's results were computed from (downloaded Dec 2026),
# so a later download can at least be checked for being the same bytes.
RECORDED: dict[str, tuple[int, str]] = {
    "07302019": (3_662_140_094, "8744aba2ea125bfdde1a340ee2cea924"),
    "08302019": (4_075_649_457, "5c8db179e4ea46ed26a93a6b3f9f5805"),
    "10302019": (3_872_931_242, "7da6127eb5082e322206fd83914e19bc"),
    "12302019": (3_524_013_057, "23514ef98821448a3f8f4c5b4095f3f5"),
    "01302020": (5_597_158_940, "baa0a7dfbf4384841a01594cd931e5c0"),
    "01302019": (4_764_426_091, "54b7afd0be7f925f7e9d67a23898827b"),
    "03272019": (5_510_131_732, "b8b7512da3f05b5565768d0da78ab36a"),
}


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
    published = _published_md5(url)
    recorded = RECORDED.get(date)
    actual = md5sum(dest)
    meta = {
        "url": url,
        "md5": actual,
        "published_md5": published,
        "recorded_md5": recorded[1] if recorded else None,
        "bytes": dest.stat().st_size,
    }
    (out / f"{date}.fetch.json").write_text(json.dumps(meta, indent=2))
    expected = published or (recorded[1] if recorded else None)
    if expected is not None and expected != actual:
        raise RuntimeError(f"md5 mismatch for {dest}: expected {expected}, got {actual}")
    how = "matches Nasdaq's published sum" if published else "matches the recorded sum" if recorded else "unchecked"
    print(f"md5 {actual} ({how}; Nasdaq publishes no checksum for most files)")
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
