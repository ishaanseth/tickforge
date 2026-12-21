# Round 233 plan: Wikipedia views of the Indian market's own pages before Nifty moves

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The page views for 2015
to 2020 are pulled from BigQuery after this plan is committed; those for 2021 to 2026 only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Round 231 applied Moat and others' (2013) weekly Wikipedia rule to the views of Indian companies' pages; its better
setting made 9.4% a year beyond the market on 2016 to 2020 but did not qualify (t 1.45). Moat and others found the
signal in the pages of the index itself and of finance topics as well as in company pages. This round uses the pages
that Indian investors read about the market as a whole: the Nifty 50, the Sensex and India's two exchanges. It is
chosen after round 231's fit, so it counts as a test (idea 323), and its fit is a check, not evidence.

## The bar (METHOD rule 4)

322 tests so far; round 233 adds 1 idea, so **323 tests**, and the bar is **0.05 / 323 = 0.000155**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Daily English Wikipedia views (desktop and mobile, `en` and `en.m`) from BigQuery's public copy of Wikimedia's
  counts, summed over these titles, which include the names and redirects the pages have had: NIFTY_50, Nifty_50,
  NIFTY, Nifty, CNX_Nifty, S&P_CNX_Nifty, BSE_SENSEX, BSE_Sensex, SENSEX, Sensex, National_Stock_Exchange_of_India,
  Bombay_Stock_Exchange.
- Weekly readings exactly as in round 231: the sum over the 7 UTC days before each week's last NSE trading day t.

## The rule (fixed now)

Round 231's rule: short the Nifty future from the close after t when the reading is above the mean of the previous Δt
weeks' readings, long otherwise, with round 138's book, round 5's costs, roll and carry; judged beyond the Nifty with
the fit-year beta, frozen.

**Grid:** Δt = 3 or 6 weeks. 2 settings.

## Data check (before any fit)

At least 90% of fit weeks must have a reading with all 7 days present, or the round stops.

## Fit and test

- Fit on September 2015 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half
  the calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

About $4 for May 2015 to December 2020 and about as much for the test years, each dry-run and logged first.
