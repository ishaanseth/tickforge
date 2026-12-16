"""Download the three daily files from Kenneth French's data library into data/french and record their md5."""

from __future__ import annotations

import hashlib
import json
import urllib.request

from r3common import BASE_URL, DATA, FILES, OUT


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    sums = {}
    for name in FILES.values():
        dest = DATA / name
        with urllib.request.urlopen(BASE_URL + name, timeout=120) as resp:  # noqa: S310
            dest.write_bytes(resp.read())
        sums[name] = hashlib.md5(dest.read_bytes()).hexdigest()  # noqa: S324
        print(name, dest.stat().st_size, sums[name])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "source_md5.json").write_text(json.dumps(sums, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
