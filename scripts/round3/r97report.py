"""Tables for round 97 (docs/round97_plan.md): python scripts/round3/r97report.py"""

from __future__ import annotations

import re

import futbook
from r3common import ROOT
from r97 import N_TESTS97, OUT97

if __name__ == "__main__":
    tone = futbook.report(97, OUT97 / "tone", "183. News tone", {"side": "Buy", "n": "Stocks a side"},
                           N_TESTS97, None)  # fmt: skip
    quiet = futbook.report(97, OUT97 / "quiet", "184. Little news", {"n": "Stocks a side"}, N_TESTS97, None)
    body = tone.split("\n\nFit years:")[0] + "\n\n" + quiet
    (OUT97 / "report.md").write_text(f"# Round 97 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"<!-- begin:round97 -->\n{body}\n<!-- end:round97 -->"
    readme.write_text(re.sub(r"<!-- begin:round97 -->.*?<!-- end:round97 -->", lambda _: block, text, flags=re.DOTALL))
    print(body)
