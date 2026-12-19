# Round 71 plan: residual momentum and intermediate momentum, fitted on eleven years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data (NSE's daily F&O files and round 10's share returns, from January 2010).

## Where the ideas come from (METHOD rule 3)

- **141. Residual momentum:** Blitz, Huij and Martens (2011, *Residual Momentum*) found that momentum in the part of a
  stock's return the market does not explain is steadier than plain momentum. Here: regress the share's daily returns
  over the 231 trading days ending 21 days before the signal on the Nifty future's (round 10's market series); the
  score is the sum of the residuals over their standard deviation. Round 47 ran a monthly version on stock futures on
  2016 to 2020 only (idea 111), where it did not qualify; it was never run on 2021 on.
- **142. Intermediate momentum:** Novy-Marx (2012, *Is Momentum Really Momentum?*) found that the return from 12 to 7
  months before predicts better than the last 6 months. The score is the share's compounded return over trading
  days 127 to 252 before the signal. Never run before.

No earlier test on 2021 to 2026 shaped either choice; round 66's 12-month momentum, which did not qualify on the
same fit years, is a different score.

## The bar (METHOD rule 4)

140 tests so far; round 71 adds 2 ideas, so **142 tests**, and the bar is **0.05 / 142 = 0.000352** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As round 66: round 10's long-short stock futures from the close after each expiry to the next expiry, beyond the
market, buying the highest scores; N = 10 or 20 (4 grid points in all); fit on expiries February 2011 to December
2020 (both scores need a year of share returns, and round 66's data starts in January 2010); each frozen rule tested
once on January 2021 to November 2026 under rule 4. A score needs 80% of its days. From this round on, each fit
setting's monthly returns are saved with the fit.
