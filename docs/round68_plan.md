# Round 68 plan: the put-call ratio and momentum that came in small steps, fitted on eleven years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data (NSE's daily F&O files from January 2010).

## Where the ideas come from (METHOD rule 3)

- **135. Low put-call ratio:** Pan and Poteshman (2006, *The Information in Option Volume for Future Stock Prices*)
  found that stocks with a low ratio of put to call trading earn more. NSE's files do not say who opened a trade, so
  the ratio here is round 10's `pcr` (idea 62): put open interest over call open interest in the next expiry's
  options on the expiry day, with the paper's direction fixed (buy the lowest ratios), not fitted. Round 10 fitted
  both directions on 2016 to 2020 only; neither qualified and neither was run on 2021 on.
- **136. Frog in the pan:** Da, Gurun and Warachka (2014) found that momentum built from many small moves lasts longer
  than momentum from a few jumps. With PRET the share's return over the 12 months to one month before the signal and
  ID = sign(PRET) × (share of down days − share of up days) over the same days, the score is PRET × (−ID): high for
  winners that rose steadily, low for losers that fell steadily. Round 23 ran a related rule on shares on 2009 to
  2016 only, where it did not qualify; it was never run on 2017 on.

No earlier test on 2021 to 2026 shaped either choice.

## The bar (METHOD rule 4)

134 tests so far; round 68 adds 2 ideas, so **136 tests**, and the bar is **0.05 / 136 = 0.000368** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As rounds 66 and 67: round 10's long-short stock futures from the close after each expiry to the next expiry, beyond
the market; N = 10 or 20 (4 grid points in all); fit on expiries February 2010 to December 2020; each frozen rule
tested once on January 2021 to November 2026 under rule 4. Frog in the pan needs 80% of its 231 days.
