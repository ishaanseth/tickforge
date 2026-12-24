# Round 62 paper record

Written by `scripts/round3/paper62.py`; do not edit by hand. No money is traded. Returns are after each part's own costs, per rupee of notional, and each month's book is the parts weighted as frozen in `results/round62/frozen.json`. The record counts from January 2027; the test before it (2021 to November 2026) earned 0.49% a month on average.

Data through 20261224. Months finished: 0.

No month has finished yet.

The last column trades B and C at the close after their signal, as `docs/METHOD.md` now requires: the book as frozen ranks them at the close it trades at, which daily data cannot fill. Under that rule round 62 did not pass its test, so the next-close column is the one to judge it by.

The trades for each day the book trades are in [`orders/`](orders/).
