# The crypto search: method

At Ishaan's request (23 December 2026) tickforge runs a crypto search **separate from the India search**. Its rounds
are numbered C1, C2, ..., it keeps **its own count of ideas and its own bar**, and its results sit apart from the
India rounds. A result in one market is never evidence for the other: an idea that works in one can be tried in the
other only as a fresh idea counted in that market's bar.

Every rule of [`../METHOD.md`](../METHOD.md) applies, with these choices made before any crypto data was looked at:

- **Data:** Yahoo's daily chart service, the same one rounds 5 and 212 to 216 used (`BTC-USD`, prices in US dollars,
  each day's bar from 00:00 UTC). Binance's public minute files (`data.binance.vision`) are not reachable from here
  and need Ishaan to allow that site.
- **Point in time and rule 1:** a signal uses closes up to day t; its trade is at the close of day t + 1.
- **Fit and test:** fit on January 2015 to December 2020, one test on January 2021 to November 2026, as in the India
  search.
- **The bar:** rule 4, with N counting every crypto idea so far (0.05 / N), the 6-month block bootstrap and the
  1.5-times-costs check.
- **Costs:** an Indian exchange's trading fee of 0.25% on each buy and each sale, plus 0.05% slippage, so 0.6% a round
  trip. Spot only: positions are long or in cash.
- **Indian tax, reported beside every result:** 30% of each round trip's gain, with no relief for losses (India does
  not let a loss on one crypto trade reduce the tax on another), and 1% TDS on each sale. The verdict under rule 4 is
  on returns after trading costs, before tax, like the India search; the after-tax numbers are reported with it, once
  with TDS recovered at the year's end and once with TDS treated as lost (the worst case).
