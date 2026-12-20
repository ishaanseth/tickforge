"""Round 115: expiry-day straddles on both indexes together (docs/round115_plan.md), idea 202.

Round 114's trade on the Nifty and Bank Nifty, the book's month being the mean of the two indexes' months.

Usage: python r115.py fit | test
"""

from __future__ import annotations

import json
import sys
from typing import Any

import numpy as np
from r3common import ROOT, save, summarise
from r105 import FIT105, SYMBOLS, TEST105, load105, qualifies
from r114 import Trade114, monthly, trades

OUT115 = ROOT / "results" / "round115"
N_TESTS115 = 202  # 201 tests to round 114, 1 idea here
ALPHA115 = 0.05 / N_TESTS115
KEYS = ("ann_return", "t_nw", "p_one_sided")


def both(per_index: list[list[Trade114]], lo: int, hi: int, gross: bool = False) -> tuple[np.ndarray, np.ndarray]:
    by: dict[int, list[float]] = {}
    for ts in per_index:
        months, r = monthly(ts, lo, hi, gross)
        for m, v in zip(months, r, strict=True):
            by.setdefault(int(m), []).append(float(v))
    ms = np.array(sorted(by))
    return ms, np.array([float(np.mean(by[m])) for m in ms])


def main(stage: str) -> None:
    days, book = load105()
    OUT115.mkdir(parents=True, exist_ok=True)
    per = [trades(s, days, book)[0] for s in SYMBOLS]
    if stage == "fit":
        s = summarise(*both(per, *FIT105))
        g = summarise(*both(per, *FIT105, gross=True))
        row = {**{k: v for k, v in s.items() if k != "monthly"}, "qualifies": qualifies(s)}
        save(OUT115 / "fit.json", {"grid": [row]})
        save(OUT115 / "gross.json", {"grid": [{k: v for k, v in g.items() if k != "monthly"}]})
        save(OUT115 / "frozen.json", {"both": row if row["qualifies"] else None})
        print(json.dumps(row))
    elif stage == "test":
        if not json.loads((OUT115 / "frozen.json").read_text())["both"]:
            print("nothing frozen")
            return
        s = summarise(*both(per, *TEST105))
        per2 = [trades(x, days, book, 2.0)[0] for x in SYMBOLS]
        s2 = summarise(*both(per2, *TEST105))
        out: dict[str, Any] = {**s, "bar": ALPHA115,
               "passes": bool(s["mean_month"] > 0 and s["years_up"] * 2 > s["years"] and s["p_one_sided"] < ALPHA115),
               "twice_costs": {k: s2[k] for k in ("ann_return", "t_nw", "p_one_sided")},
               "2021_2023": summarise(*both(per, 202101, 202312))["ann_return"],
               "2024_on": summarise(*both(per, 202401, 202612))["ann_return"],
               "each_index": {x: {k: summarise(*monthly(ts, *TEST105))[k] for k in KEYS}
                              for x, ts in zip(SYMBOLS, per, strict=True)}}  # fmt: skip
        save(OUT115 / "test.json", out)
        print(json.dumps({k: v for k, v in out.items() if k != "monthly"}))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
