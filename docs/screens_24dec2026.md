# Three ideas that did not become rounds (24 December 2026)

The next-rounds plan of 24 December listed five India and crypto ideas. The crypto leverage flush ran as round C18 and
share lending as round 274. The other three stopped at the checks below. None had a return computed, so none is counted.

## MSCI and FTSE index changes: the data is out of reach

Foreign index funds must trade Indian shares when MSCI or FTSE Russell changes its indices. Both publish their review
lists, but this machine's network settings do not allow their sites. No other route to the lists was tried. The hosts the
lists sit on are `app2.msci.com` and `www.msci.com` (MSCI) and `research.ftserussell.com` and `www.lseg.com` (FTSE
Russell). Their terms of use have not been read either, and would have to allow this use.

## The 11:00 expiry-day variance premium: paper record only

The idea sells Nifty's expiry-day straddle at 11:00 only when it costs more than the morning's own variance says it
should. [`METHOD.md`](METHOD.md) rule 3 lets an idea be tested on seen years only if its plan can show that no earlier
test on them shaped it. That case cannot be made honestly:

- Round 262 tested selling Nifty straddles on 2024 to June 2026, every day and on expiry days only, and expiry days were
  the setting that earned.
- This idea was written down after that result was known, on the same index, the same days, the same side and the same
  test years. Its gap measure comes from the volatility literature, but the choice to apply it to Nifty expiry days does
  not.

A screen on June 2021 to December 2023 also asked whether the gap picks days at all
([`results/screens/expiry_1100.json`](../results/screens/expiry_1100.json), no profit computed). The straddle was
dearer than the forecast on 78% of 134 expiry days: 93% in 2021, 90% in 2022 and 58% in 2023. So the rule is close
to round 262's in the first two years and a real choice only in the third. It is written out for the paper record in
[`paper_1100_variance.md`](paper_1100_variance.md).

## Dispersion: selling Nifty straddles and buying its members' straddles

The trade earns only if index options are dearer, against what follows, than the options of the index's members. The
rounds already run on the fit years say the opposite for India:

| Straddles sold, hedged daily | Years | Before costs, a year of notional | Source |
|:---|:---|---:|:---|
| Nifty, monthly | 2009 to 2016 | about 5% to 6% | round 7: 3.8% after costs, which took about 1.7% a year |
| 50 most active stock options | July 2016 to 2020 | 13.0% | round 12 |

Buying the stock side would pay that 13% premium, plus about 10% a year in round 12's option and hedge costs, to collect
about 6%. The trade loses before any spread is charged, so it fails the plan's spread check and is dropped. The two
rounds cover different years, so this is a comparison of sizes, not a test; the gap is wide enough to settle it.
