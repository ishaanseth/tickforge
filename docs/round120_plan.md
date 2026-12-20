# Round 120 plan: promoter deals and buybacks in the news

Written and committed before any of these rules was run on any years, under [`METHOD.md`](METHOD.md). The news for
2015 to 2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for
2021 to 2026 is downloaded only if a setting qualifies on the fit years.

## Where the ideas come from (METHOD rule 3)

In India most listed companies have a controlling promoter group, and its trades in its own shares are among the
best-informed in the market. Studies of Indian insider disclosures (for example Chauhan, Chaturvedula and Iyer 2014
on promoter trades, and Lakonishok and Lee 2001 for the US) find that shares rise after insiders buy and fall after
they sell. Ikenberry, Lakonishok and Vermaelen (1995) found that US shares drift up for months after buyback
announcements, and Indian buybacks are similar signals from the same promoters. Promoters pledging shares for loans
is widely read in India as a sign of strain. The exchanges' own disclosure files cannot be downloaded here (NSE and
BSE refuse automated downloads), so this round reads the same events from the web addresses of news articles in
GDELT, which for Indian business sites carry the headline's words. The arXiv literature on trading from headlines
(Lopez-Lira and Tang 2023, arXiv 2304.07619) is the other source: it reads headlines for what happened, not only their
tone. No round has used promoter trades, pledges or buybacks; rounds 97, 99, 110 and 111 used company news by tone,
size, rating agencies and regulators. None of these ideas was chosen from a test-year result of this project, so
they are new: ideas 207, 208 and 209, each with a real fit.

## The bar (METHOD rule 4)

206 tests so far; round 120 adds 3 ideas, so **209 tests**, and the bar is **0.05 / 209 = 0.000239**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`), as in round 97,
  with round 97's name map ([`results/round97/name_map.json`](../results/round97/name_map.json)) to tie an article
  to a share. GDELT asks to be credited; its data is free to use.
- An article is read from its web address, lower-cased. Words are runs of letters between other characters.
  - **Promoter buying (207):** the address has the word promoter or promoters, a buying word (buy, buys, buying,
    bought, hike, hikes, hiked, raise, raises, raised, increase, increases, increased, ups, acquire, acquires,
    acquired, creeping, purchase, purchases, purchased, adds), no selling word, no pledge word, and not buyback or
    buy-back.
  - **Buyback (208):** the address has buyback or buy-back.
  - **Promoter selling or pledging (209):** the address has promoter or promoters and either a selling word (sell,
    sells, selling, sold, offload, offloads, offloaded, trim, trims, trimmed, cut, cuts, pare, pares, pared, dilute,
    dilutes, diluted, ofs, exit, exits, reduce, reduces, reduced, divest, divests, divestment, or the phrases
    offer-for-sale and stake-sale) or a pledge word (pledge, pledges, pledged, pledging) with no release word
    (release, releases, released, revoke, revokes, revoked, reduce, reduces, reduced, cut, cuts, free, frees, freed,
    lower, lowers, lowered).
- Articles are dated by GDELT's UTC publication day. A signal read at the close of expiry day t uses whole UTC days
  1 to W before day t, and trades at the close of day t + 1 (rule 1).

## The book (fixed now)

Round 83's event book on round 10's long stock-futures context: at each monthly expiry, the shares with at least one
article of the idea's kind in the last W days are bought (207, 208) or sold (209) in equal rupees, from the next
close to the next expiry, with round 10's returns and `side_cost10` once per period. With fewer than 3 such shares the
period is flat. Monthly returns are judged beyond the market, with the beta to the Nifty future fitted on the fit
years and frozen.

**Grid:** W = 30 or 60 days for each idea, 6 settings in all.

## Data check (before any fit)

For each idea, at least 90% of fit periods must have 3 or more shares for W = 60, or that idea stops; W = 30 is fitted
only if it meets the same test.

## Fit and test

- Fit on expiries June 2015 to December 2020 (GDELT version 2 starts in February 2015). A setting qualifies with a
  Newey-West t of at least 2, more than half the calendar years up and at most 10% of months skipped; for each idea
  the best qualifying fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- A frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Note added before the data check: the fit starts in July 2016

The plan above named round 10's long context (2010 on) and a fit from June 2015. When the data check was first run,
this machine no longer held the F&O day files before May 2016 (they were downloaded in an earlier session, and NSE now
refuses automated downloads), so the long context could not be built. The round therefore uses round 10's own context
and fit years, expiries July 2016 to December 2020, as rounds 96 to 111 did. Nothing else changes, and no return had
been computed when this was decided.

## Cost of the data

The fit years' query scans about 163 GB (about $0.93 at $6.25 a TB), logged before it runs. The test years would scan
about as much again.
