# Round 250 paper record: shares held only during the session

Written by `scripts/round3/paper250.py`; do not edit by hand. No money is traded. Each evening the frozen model ranks the day's 200 most traded shares; the 10 highest are to be bought and the 10 lowest sold at the next open, both closed at that day's close, with the plan's intraday costs. On 2021 to November 2026 the book made 53.4% a year after costs (Newey-West t 7.96), which passed rule 4, but the gain sat in selling shares without futures at NSE's printed opening price, and at twice the costs it made 4.6% a year. This record checks whether the pattern lasts; it cannot check whether the opening price can really be had.

Data through 20261223. Days booked from January 2027: 0. Months finished: 0.

Too few finished months to judge yet.

Each evening's orders are in [`orders/`](orders/); the booked days are in [`ledger.csv`](ledger.csv).
