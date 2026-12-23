# Crypto round C5 plan: Wikipedia attention and an Ether catch-up

Written and committed before running anything. Same method as C1 to C4 ([`METHOD.md`](METHOD.md)): Yahoo daily
closes (UTC days), long or cash, 0.3% a side, one test January 2021 to November 2026.

## The ideas (crypto ideas 14 and 15)

14. **Attention spikes:** daily views of the English Wikipedia article "Bitcoin" (Wikimedia's pageview service, user
    agents only, from July 2015). When a day's views are more than twice their average over the 30 days before it,
    the crowd is piling in, which is often said to mark a short-term top: go to cash for the next 7 days; hold Bitcoin
    otherwise. Views for UTC day t are known after that day ends, so a spike on day t moves the position at the close of
    day t + 1 (cash over days t + 2 to t + 8). Fit July 2015 to December 2020.
15. **Ether catch-up:** when Bitcoin beat Ether by more than 3% on day t, hold Ether over day t + 2 (bought at the close
    of t + 1), on the idea that Ether follows Bitcoin's lead with a lag. Cash otherwise. Fit 2018 to 2020 (Ether's prices
    start in November 2017).

## The bar

15 crypto ideas so far, so the bar is **0.05 / 15 = 0.0033**, with the 6-month block bootstrap and the 1.5-times-costs
check. Qualify on the fit with a Newey-West t of at least 2 and more than half the calendar years up. Buy-and-hold and
the Indian-tax figures are reported beside.

## Amendment 1 (before the fit)

Wikimedia's pageview service refused this project's generic client name with "too many requests" twice, so the
views come instead from Google BigQuery's public copy of Wikimedia's hourly page-view dumps (CC0, the source rounds 96
and 231 used), English desktop and mobile (`en`, `en.m`) summed by UTC day; that copy does not split users from
automated agents. Only the fit years (May 2015 to December 2020, about $4.70 of queries) were pulled; the test years
are pulled only if idea 14 qualifies. Every day from 1 May 2015 is present. The spike days are computed in BigQuery
and saved in `results/crypto/C5/wiki_spikes.json`; the fit runs from July 2015 as planned.
