"""Download NSDL's daily FPI investment pages, one per month (round 183): python fpidaily.py

Saves each month's page to data/fpi183/YYYYMM.html and the md5s to results/round183/pages.json. Polite: one request
every two seconds, a generic client name.
"""

from __future__ import annotations

import calendar
import hashlib
import http.cookiejar
import json
import re
import time
import urllib.parse
import urllib.request

from r3common import ROOT

URL183 = "https://www.fpi.nsdl.co.in/web/Reports/Archive.aspx"
RAW183 = ROOT / "data" / "fpi183"
OUT183 = ROOT / "results" / "round183"
MONTHS = [(y, m) for y in range(2010, 2027) for m in range(1, 13) if (y, m) <= (2026, 12)]


def fetch(opener: urllib.request.OpenerDirector, date: str) -> str:
    page = opener.open(URL183, timeout=60).read().decode("utf-8", "replace")
    form = {m.group(1): m.group(2) for m in re.finditer(r'name="(__[A-Z]+)"[^>]*value="([^"]*)"', page)}
    form.update({"txtDate": date, "hdnDate": date, "__EVENTTARGET": "btnSubmit1", "__EVENTARGUMENT": ""})
    body = urllib.parse.urlencode(form).encode()
    raw: bytes = opener.open(URL183, body, timeout=60).read()
    return raw.decode("utf-8", "replace")


def main() -> None:
    RAW183.mkdir(parents=True, exist_ok=True)
    OUT183.mkdir(parents=True, exist_ok=True)
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", "Mozilla/5.0 (compatible; research-client)")]
    md5s = {}
    for y, m in MONTHS:
        path = RAW183 / f"{y}{m:02d}.html"
        if not path.exists():
            last = calendar.monthrange(y, m)[1]
            date = f"{last:02d}-{calendar.month_abbr[m]}-{y}"
            for attempt in range(3):
                try:
                    path.write_text(fetch(opener, date))
                    break
                except OSError:
                    time.sleep(10 * (attempt + 1))
            time.sleep(2)
        if path.exists():
            md5s[path.name] = hashlib.md5(path.read_bytes()).hexdigest()  # noqa: S324
    (OUT183 / "pages.json").write_text(json.dumps(md5s, indent=1) + "\n")
    print(len(md5s), "pages")


if __name__ == "__main__":
    main()
