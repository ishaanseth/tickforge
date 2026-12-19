# Round 81 plan: what option trading says about the share

Written and committed before these rules were run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the ideas come from (METHOD rule 3)

Two findings from US options say that informed traders show up in option volume before the share moves:

- Johnson and So (2012, *The option to stock volume ratio and future returns*): shares whose options trade heavily
  against the share itself earn less over the next month, because traders with bad news find options the cheaper way
  to sell.
- Pan and Poteshman (2006, *The information in option volume for future stock prices*): shares with heavy put buying
  against call buying earn less over the following weeks.

No round has used option trading volume. Round 68 and round 10's put-call ratio used option open interest on the
expiry day, which is positioning, not trading; round 43 compared futures trading with share trading. Neither idea
was chosen from a result of this project, so both are new (160 and 161), with a real fit on 2010 to 2020.

- **160. Option to share trading:** over the 20 F&O file days up to each monthly expiry, the rupees of the stock's
  options traded (notional, calls and puts, all expiries) over the rupees of its shares traded. Buy the lowest, sell
  the highest.
- **161. Put to call trading:** over the same 20 days, the rupees of puts traded over the rupees of calls. Buy the
  lowest, sell the highest.

NSE reports option turnover as notional rupees in both its old and its 2024 file formats (checked on INFY: strike
plus premium times lot size times contracts), so the ratios mean the same thing throughout.

## The bar (METHOD rule 4)

159 tests so far; round 81 adds 2 ideas, so **161 tests**, and the bar is **0.05 / 161 = 0.000311**, with the
bootstrap and 1.5-times-costs checks.

## Book, grid, fit and test

- **The book:** round 10's long-short stock futures from the close after each monthly expiry to the next, beyond the
  market, on round 66's context from 2010 (`futbook`).
- **Grid:** N = 10 or 20 stocks a side, for each idea.
- **Data check:** the median fit period must have at least 4N stocks with a score.
- **Fit** on expiries February 2010 to December 2020 (t of at least 2, more than half the years up, at most 10%
  skipped; the best fit Sharpe frozen with its beta), the fit years before costs as a description, then **one test**
  of each frozen rule on January 2021 to November 2026 under rule 4.
