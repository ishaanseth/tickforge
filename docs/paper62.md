# Paper record for round 62's book

Round 62's book of four parts passed its one test on 2021 to November 2026 (5.9% a year after costs, p 0.0003
against a bar of 0.0004). Its parts were chosen after their own fits had been seen, so the next proof is a record
on months nobody has seen yet. This is that record. No money is traded.

## What runs

[`scripts/round3/paper62.py`](../scripts/round3/paper62.py), each weekday evening, from
[`.github/workflows/paper.yml`](../.github/workflows/paper.yml) or by hand with `make paper`:

1. **Download.** NSE's daily F&O and share files from 1 November 2026 to today, from `nsearchives.nseindia.com`,
   and Yahoo's daily prices for Nifty BeES, Junior BeES, Bank BeES and Gold BeES. A weekday with no F&O file four
   days later is kept as a holiday. The files stay in `data/paper62/` (kept between runs by the workflow's cache).
2. **Rebuild the parts with the research code, unchanged.** A is round 12's short delta-hedged straddles on the 20
   stocks with the dearest options; B is round 59's stock futures away from max pain on the day before expiry,
   20 a side; C is round 61's month's winners on the day before expiry, 20 a side; D is round 56's switch among the
   four ETFs (6-month look-back, the top one), over 6.5% a year of cash. Each keeps its own round's costs.
3. **Weight them** with the weights frozen in `results/round62/frozen.json` (A 0.14, B 0.46, C 0.30, D 0.10).
4. **Write** `paper/round62/ledger.csv` (each finished month), `summary.json` and `README.md`, and, for each day
   from 18 December 2026 on which the book trades, `paper/round62/orders/YYYYMMDD.json`: B and C's buys and sells
   on the day before an expiry, A's straddles on the day after one, and D's ETF at each month end.

The workflow commits anything new. A month counts from January 2027 once all four parts have finished it: A, B and C
finish at the month's stock expiry, D at the calendar month's end.

## What differs from the research, and by how much

Only the share returns used for the corporate-action check and for C's scores. The research took them from round
8's panel, which follows a share across ISIN changes and corrects splits from Yahoo's events; here they are each
day's close over NSE's previous close, with round 8's rule for moves beyond 40%. D's moves beyond 15% are set to
zero rather than compared with an index.

`python scripts/round3/paper62.py replay` runs this script's way on January to November 2026, months the test saw,
and compares it with round 62's own parts ([`results/round62/paper_replay.json`](../results/round62/paper_replay.json)):

| Part | Largest monthly difference | Mean month, research | Mean month, this script |
|---|---:|---:|---:|
| A. Dearest options | 0.00% | −0.67% | −0.67% |
| B. Away from max pain | 0.00% | 0.93% | 0.93% |
| C. Month's winners | 0.17% | 1.20% | 1.18% |
| D. ETF switch | 0.03% | −0.35% | −0.35% |

The ETF picks match the research's at each of the 13 month ends from November 2025 to November 2026, and B's and
C's order lists match the research's picks for the November 2026 expiry, except that B's research book later drops a
share that moved more than 20% on expiry day, which no one can know at the time.

## The next-close book

Under the stricter rules in [`METHOD.md`](METHOD.md), B and C trade at the close after their signal: ranked two trading days before expiry, held from the close one day before. Round 62 does not pass its test that way (p 0.00055 against 0.000397). The ledger shows this next-close book in its own column, and the order lists for it come two trading days before each expiry, so it is the column to judge the record by.

## Reading the orders

The research trades B and C at the same close it ranks them on. A person following the orders would have to rank
on prices a little before the close. Round 62's diagnostics ranked them a day earlier instead, which still earned
5.8% a year on the test (p 0.0006), so the edge does not depend on that last close.

## What would end it

Nothing here stops the record. The test said the book earns about 0.5% a month with a monthly standard deviation of
about 1%, so a year of paper months will say little on its own; two or three years will say more. The record is
judged against those numbers, not refitted.

## Round 66's rule

Round 66's 52-week-high rule on stock futures, fitted on eleven years, earned 12.7% a year beyond the market on 2021
to November 2026 (p 0.061), short of the bar. It was pre-registered and tested once, so its forward record is worth
keeping too. [`scripts/round3/paper66.py`](../scripts/round3/paper66.py) runs it unchanged on the same evening files
(from November 2025, for the year of share returns its score needs) and writes [`paper/round66/`](../paper/round66/):
a ledger of each finished month from January 2027, beyond the Nifty future with the frozen fit beta, and on each
expiry day the 10 futures to buy and 10 to sell at the next day's close.

Two things differ from the research. Share returns come from NSE's closes, with bonus issues and splits taken out where
a stock future's lot size for the same expiry changes overnight, which is how NSE marks them; the research used round
8's panel. The market is the near Nifty future's daily move, from the same files. Replayed on January to November 2026
([`results/round66/paper_replay.json`](../results/round66/paper_replay.json)), the paper code's monthly returns are
within 1.0% of the research's in every month, averaging 0.67% a month against 0.73%.

## Round 9's Nifty weekly straddle

Round 9 ran round 7's frozen hedged straddle, with no fit and no changes, on Nifty's weekly options: sell the
at-the-money straddle at the close after each weekly expiry, hedge its direction at every close with Nifty futures,
and hold it to the next expiry. On February 2019 to December 2026 it earned 3.4% a year of notional after costs, up in
all 8 years, with p 0.0033, short of the bar its tests set. Those years have been seen, so under
[`METHOD.md`](METHOD.md) rule 3 only new years can show whether it holds.

[`scripts/round3/paper9.py`](../scripts/round3/paper9.py) keeps its forward record from the first weekly expiry of
2027, with no money in, using round 9's own code on the F&O files `paper62.py` downloads and Yahoo's daily index
closes. Run on round 9's own files, it reproduces round 9's research run on all 103 weekly periods of 2025 and 2026
exactly ([`results/round9/paper_replay.json`](../results/round9/paper_replay.json)). The record is in
[`paper/round9/`](../paper/round9/) and updates with the others each weekday evening.
