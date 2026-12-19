"""Round 62 judged again under the point-in-time rules of docs/METHOD.md, which apply from round 63.

    python scripts/round3/r62rejudge.py

Rule 1 says a signal known at one close trades at the next close. Round 62's parts B and C ranked shares at the close
they traded at, so here they are taken as r62diag.py ran them: ranked two trading days before expiry and traded from
the close one day before. Parts A and D already traded at the close after their signal. The bar stays 0.05 / 126.
Reads results/round62/test.json and diagnostics.json; writes results/round62/rejudged.json.
"""

from __future__ import annotations

import json
from typing import Any

from r3common import save
from r62 import ALPHA62, OUT62


def main() -> None:
    test = json.loads((OUT62 / "test.json").read_text())
    nxt = json.loads((OUT62 / "diagnostics.json").read_text())["signal_a_day_earlier"]["book"]
    passes = bool(nxt["ann_return"] > 0 and nxt["years_up"] * 2 > nxt["years"] and nxt["p_one_sided"] < ALPHA62)
    out: dict[str, Any] = {
        "as_run": {k: test[k] for k in ("ann_return", "sharpe", "p_one_sided", "years_up", "years", "passes")},
        "next_close": {**nxt, "passes": passes},
        "bar": ALPHA62,
        "verdict": "passes" if passes else "fails under next-close trading",
        "test_years_reused": (
            "Part B's idea came from rounds 57 and 58; round 58 had already tested max pain on index futures on "
            "2021 to 2026, so B's selection was not blind to the test years."
        ),
    }
    save(OUT62 / "rejudged.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
