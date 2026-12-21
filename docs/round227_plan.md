# Round 227 plan: following foreign investors into sectors

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The NSDL reports for
2012 to 2020 are downloaded after this plan is committed and before any return is looked at; the reports for 2021 to
2026 are downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Froot, O'Connell and Seasholes (2001, *The portfolio flows of international investors*) found that foreign investors'
flows into emerging markets persist and predict those markets' returns. Rounds 93, 177, 183, 190 and 191 tested
foreign flows into India as a whole and found nothing. NSDL also reports foreign portfolio investors' net investment
in each sector every fortnight, which this project has not used. If their buying in a sector persists, the sectors
they have just bought should do better than the rest. The idea comes from that literature and from the untested
sector split, not from any test-year result of this project, so it is idea 317, with a real fit.

## The bar (METHOD rule 4)

316 tests so far; round 227 adds 1 idea, so **317 tests**, and the bar is **0.05 / 317 = 0.000158**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSDL's fortnightly sector-wise FPI reports (`www.fpi.nsdl.co.in`, an allowed site), one static page per fortnight
  from February 2012. Each gives, per sector, the equity assets under custody and the equity net investment in rupees.
- Round 6's eight sector indices that NSDL's sectors can be matched to: IT (Software & Services), Bank (Banks), Auto
  (Automobiles & Auto Components), FMCG (Food, Beverages & Tobacco plus Household & Personal Products), Pharma
  (Pharmaceuticals & Biotechnology), Metal (Metals & Mining), Realty (Realty) and Energy (Oil & Gas plus Utilities).
  Round 6's PSU Bank index has no NSDL sector and is left out.
- NSDL's publication dates are not recorded, so a report for the fortnight ending on day D is used only from the first
  trading day at least 15 calendar days after D (rule 2). The signal is read at that close and traded at the next
  (rule 1).

## The book (fixed now)

Round 6's hedged sector book (`book6`): at each new report, score each sector by its equity net investment over the
last F fortnights divided by its equity assets under custody at the start of those fortnights; hold the k highest
scores in equal parts, short Nifty futures for the same value, until the next report, with round 6's costs. Judged
beyond the Nifty with the fit-year beta, frozen.

**Grid:** F = 1 or 3 fortnights, k = 2 or 3 sectors. 4 settings.

## Data check (before any fit)

At least 90% of the fit years' fortnights must have a report that parses with all eight sectors, or the round stops.

## Fit and test

- Fit on May 2012 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing: about 210 public pages for the fit years, fetched once, a second apart.
