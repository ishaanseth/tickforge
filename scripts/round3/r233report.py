"""Tables for round 233 (docs/round233_plan.md): python scripts/round3/r233report.py"""

from __future__ import annotations

import json
import re

from r3common import ROOT
from r233 import ALPHA233, OUT233

if __name__ == "__main__":
    s = json.loads((OUT233 / "stopped.json").read_text())
    gb = s["dry_run_2015_may_dec_bytes"] / 1e9
    body = (
        f"Not run. BigQuery's dry run for the planned titles over May to December 2015 alone came to {gb:.0f} GB "
        "(about $1.80), so the fit years would have cost about $15, about four times the plan's estimate, and the "
        "test years as much again. The round was stopped before any data was pulled; nothing was fitted or tested, "
        f"and the idea counts as a test (the bar would have been p below {ALPHA233:.6f})."
    )
    (OUT233 / "report.md").write_text(f"# Round 233 results\n\n{body}\n")
    readme = ROOT / "README.md"
    text = readme.read_text()
    readme.write_text(re.sub(r"<!-- begin:round233 -->.*?<!-- end:round233 -->",
                             lambda _: f"<!-- begin:round233 -->\n{body}\n<!-- end:round233 -->", text,
                             flags=re.DOTALL))  # fmt: skip
    print(body)
