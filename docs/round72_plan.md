# Round 72 plan: downside beta and coskewness, fitted on ten years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data.

## Where the ideas come from (METHOD rule 3)

- **143. Downside beta:** Ang, Chen and Xing (2006, *Downside Risk*) found that stocks that fall most with the market
  on its down days earn more, as a reward for that risk. The score is the share's beta on the Nifty future over the
  days of the last 252 when the market's return was below its mean over those days. The book buys the highest.
- **144. Coskewness:** Harvey and Siddique (2000, *Conditional Skewness in Asset Pricing Tests*) found that stocks
  whose returns rise least when market volatility jumps (negative coskewness) earn more. The score is minus the
  coskewness over the last 252 days: mean(e_i e_m²) / (sd(e_i) var(e_m)), with e the deviations from each mean. The
  book buys the most negative coskewness.

Neither was run before in this repo, and no earlier test on 2021 to 2026 shaped either. Round 15's betting against
beta (tested and failed on 2021 to 2026) used ordinary beta and the opposite direction; these scores follow their
own papers.

## The bar (METHOD rule 4)

142 tests so far; round 72 adds 2 ideas, so **144 tests**, and the bar is **0.05 / 144 = 0.000347** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As round 71: round 10's long-short stock futures from the close after each expiry, beyond the market; N = 10 or 20
(4 grid points); fit on expiries February 2011 to December 2020 (a year of returns is needed first); each frozen rule
tested once on January 2021 to November 2026 under rule 4. A score needs 80% of its 252 days, with market and share
returns both present.
