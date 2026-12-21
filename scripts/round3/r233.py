"""Round 233: Wikipedia views of the Indian market's own pages before Nifty moves (docs/round233_plan.md), idea 323.

Stopped before any data was pulled: BigQuery's dry run for May to December 2015 alone came to 316 GB (about $1.80),
so the fit years would have cost about $15 against the plan's estimate of about $4. The idea counts as a test.
"""

from __future__ import annotations

from r3common import ROOT, save

OUT233 = ROOT / "results" / "round233"
N_TESTS233 = 323  # 322 tests to round 232, 1 idea here
ALPHA233 = 0.05 / N_TESTS233
DRY_2015_BYTES = 315_560_784_482

if __name__ == "__main__":
    OUT233.mkdir(parents=True, exist_ok=True)
    save(OUT233 / "stopped.json", {"reason": "data cost about four times the plan's estimate",
                                   "dry_run_2015_may_dec_bytes": DRY_2015_BYTES, "pulled": False})  # fmt: skip
