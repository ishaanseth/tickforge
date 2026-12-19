# Round 65 plan: idiosyncratic volatility in stock futures

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Ang, Hodrick, Xing and Zhang (2006, *The Cross-Section of Volatility and Expected Returns*, Journal of Finance) found
that stocks whose returns moved most apart from the market over the past month earn less the next month. The idea is
taken from that paper. Earlier rounds tested related signals on shares or futures: low total volatility on shares
(idea 49, tested and failed on 2017 to 2026), betting against beta (75) and lottery stocks (76) on stock futures, the
last two never tested. Those results did not shape this plan, which follows the paper's own signal on futures. No
rule of this round has been run on any years.

## The bar (METHOD rule 4)

128 tests so far; round 65 adds 1, so **129 tests**, and the bar is **0.05 / 129 = 0.000388**, with the bootstrap and
1.5-times-costs checks.

## The idea (129), and its grid

- **Data:** round 10's stock futures, its split-adjusted share returns and its Nifty futures returns. No new files.
- **The signal, on each monthly expiry day E:** regress the share's daily returns over the L trading days to E's close
  on the Nifty future's (round 10's market series), with at least 80% of the days present; idiosyncratic volatility
  is the standard deviation of the residuals. The score is minus that, so the book buys the calmest stocks.
- **The book:** round 10's, from the next day's close to the next expiry, N stocks a side, beyond the market.
- **Grid:** L = 21 or 63 days; N = 10 or 20. 4 grid points.

## Fit and test

As round 64, with the shared book in `scripts/round3/futbook.py`: fit on expiries July 2016 to December 2020, test
once on January 2021 to November 2026 under rule 4, if anything is frozen.
