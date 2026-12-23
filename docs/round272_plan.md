# Round 272 plan: pooled smart-beta and secondary index changes

Written and committed before any return was computed for this round, under [`METHOD.md`](METHOD.md) (rules 1 to 5).
Nothing has been read yet but earlier rounds' code. The change notices come from NSE Indices' public press release
list (`www.niftyindices.com/press-release`), fetched with a generic client name and saved in `data/niftyidx272/`
with their md5s; only their dates, headings, effective dates and the names and symbols in their tables are read.
Prices come from NSE's share files already in `data/nsecm/cm/` (round 250's panel) and F&O files in `data/nsefo/`
(round 251's futures), and round 5's Nifty file.

One idea: **India idea 377**. Ideas 377 and 378 are counted in this batch, so **N = 378** and the bar is
**0.05 / 378 = 0.000132**, with the 6-month block bootstrap and the 1.5-times-costs check of rule 4.

## Where the idea comes from (METHOD rule 3)

Rank 2 in [`IDEA_METHODS.md`](IDEA_METHODS.md) (section 2.2, forced flows). Funds that track an index must buy its
new members and sell its leavers at the close before the change takes effect, whatever the price (Shleifer 1986;
Chen, Noronha and Singal 2004). Rounds 35, 37 and 45 tested the Nifty 50 and Nifty Next 50 alone and had too few
events. Passive and smart-beta money in India grew into the Midcap 150, Smallcap 250 and factor indices (momentum, low
volatility, alpha, quality), whose reviews change far more names, so pooling them gives many more events. The idea
was written from that reasoning before any look; **no test-year result shaped it**, and it does not build on an
earlier round's test. Rounds 35, 37 and 45 are the closest tested rounds; their Nifty 50 and Next 50 events are left
out here (see below), so this round's events do not overlap theirs.

## Events

- **Notices.** Every item on the press release list dated 2 May 2016 (the first F&O file on disk) to 16 December 2026
  whose title mentions a change, replacement, inclusion, exclusion, revision, review, rebalancing or reconstitution, or
  names one of the indices below, leaving out fixed income, debt, SME and IPO indices (round 35's filters, widened by
  the index names and "reconstitut" / "review"). Each notice is read as text (`pdftotext -layout`, as round 35).
- **Indices pooled:** Nifty Midcap 150, Nifty Smallcap 250, Nifty200 Momentum 30, Nifty Midcap150 Momentum 50,
  Nifty100 Low Volatility 30, Nifty Alpha 50, Nifty200 Quality 30 (each under any spelling of its name: spaces, case,
  "NIFTY"/"Nifty", a trailing "Index" or colon). A notice's section for an index is the one headed by its name.
- **Additions and deletions** are the table rows after "being included" / "will be included" / "following
  inclusion" and "being excluded" / "will be excluded" / "following exclusion" in that section, read as round 35
  reads them (symbol from the row; a name without a symbol matched through any notice that prints both).
- **Dates.** The announcement date is the item's date on the press release list. The effective date is the first
  date after "effective from" / "w.e.f." in the notice (round 35's reader). A share announced again for the same
  index and direction before its effective date (a notice moving the date) is one event: the first announcement and
  the latest effective date.
- **Tier moves left out.** A share that the same notice also adds to or drops from the Nifty 50, Nifty Next 50 or
  Nifty 100 is left out and counted: a move between tiers makes the larger index's funds trade the other way.
- **One position per share and effective date.** Across the pooled indices, a share's additions count +1 and its
  deletions -1 for one effective date; the sign of the sum is the event's direction, and a sum of zero (for instance a
  move from the Smallcap 250 to the Midcap 150) is left out and counted. The announcement date is the earliest among
  the share's rows for that date.
- The parsed list is saved as `results/round272/events.json` (announcement date, effective date, index, symbol,
  add or delete; facts only), with the netted events and every drop and its reason.

## Legs (fixed before any return)

- **Entry** at the close of the first trading day after the announcement date (notices often come after the close).
  **Exit** at the close of the last trading day before the effective date (the close at which index funds trade). An
  event whose entry day is not before its exit day is dropped and counted.
- **Which instrument** is decided from the entry day's own F&O file: if the share has a near-month stock future
  traded (contracts above zero) that day, the leg is that future (rolled at expiry as in round 251), long for an
  addition and short for a deletion. Otherwise an addition is bought as shares (delivery) and a deletion is skipped and
  counted (shares without futures cannot be shorted overnight).
- **Hedge.** Every leg is hedged with a Nifty future of the same value the other way (round 5's `market`, as rounds 35,
  45 and 258), so an addition earns its return less Nifty's and a deletion earns Nifty's less its own.
- **Book.** Capital is split equally among the legs open each day; flat when none is open. A day's return is the mean
  of the open legs' hedged returns. A futures day with no futures close uses the share's return; a day with neither
  counts as zero and is counted. A month's return is the sum of its days.
- **Costs** per leg opened and per leg closed, spread as in round 258: stock futures half of round 251's round trip
  (0.131%) each side; shares round 258's delivery round trip; plus round 5's Nifty futures costs for the hedge.
- **The share must have traded:** a close on at least 60 of the 80 trading days before the announcement (round 35) and
  on the entry and exit days, else dropped and counted as "not placed".
- One setting, no grid.

## Windows

Fit: events entered May 2016 to December 2020, monthly returns May 2016 to December 2020. Test: January 2021 to
November 2026. A position open across 31 December 2020 counts its days in the month they fall in.

## Data check (before the fit)

The events per index and year, how many were placed, and each drop with its reason. **The check fails** if fewer than
20 legs are placed in the fit or in the test, or if more than 10% of the netted events in either window cannot be
placed for want of a symbol or prices (skipped deletions without futures, tier moves and netted-out rows do not count
toward that limit: the rule cannot trade them by design). A failed check is the result unless a fix of the notice
reader is written here as an amendment before the fit.

## Fit and test

- The setting qualifies on the fit with a Newey-West t of at least 2 and more than half the calendar years up.
- Before costs on the fit years: a description only.
- If it qualifies, it runs once on January 2021 to November 2026 and passes only on rule 4. Reported beside: twice
  the costs, the test's two halves, and the addition and deletion legs separately.

## References

Shleifer, A. (1986). Do demand curves for stocks slope down? *Journal of Finance* 41(3), 579-590.
Chen, H., Noronha, G. and Singal, V. (2004). The price response to S&P 500 index additions and deletions. *Journal of
Finance* 59(4), 1901-1930.

## Amendment 1 (23 December 2026, after reading the notices' layout and before any data check or return)

Written after the notices were downloaded (218 notices from 2 May 2016 to 16 December 2026, filters as above with
"Nifty IPO", "SME Emerge", launches, ESG and bond indices also left out) and their headings listed, before any event
was matched to a price.

- **Effective date per section.** Some notices give different effective dates for different indices. A section's
  own "effective from" / "w.e.f." date is used when its lines carry one; otherwise the notice's first one.
- **Deferred changes (March 2020).** The reviews announced on 18 February, 12 March and 19 March 2020 for 27 March
  2020 were deferred on 23 March 2020 and voided on 13 May 2020; the one change announced on 23 March 2020 for 27
  March was deferred on 25 March. Such an event is closed at the close of the first trading day after its deferral
  notice (what a trader could do on the day), and dropped if that is not after its entry day.
- **Two drops that the rule cannot trade by design**, counted under their own reasons and, like skipped deletions,
  not toward the 10% limit: a share with fewer than 60 closes in the 80 trading days before the announcement (a new
  listing or a demerged company joining at once), and a share with no close on its exit day because it stopped
  trading (a merger or delisting). A symbol that cannot be found in the share files at all still counts toward it.
- Headings are matched after lower-casing and dropping everything but letters and digits, and a trailing "index" or
  "no change". The Nifty Quality 30 before its June 2018 renaming is not the Nifty200 Quality 30 and is not used.

## Result (23 December 2026)

- Notices: 218 read; 3,688 rows for the pooled indices after tier moves (170) and repeats; 2,833 events per share and
  effective date after netting (318 netted out). Saved in `results/round272/events.json`.
- Data check passed: 648 legs in the fit (480 additions, 168 deletions; 295 on futures) and 1,121 in the test; under
  0.5% of events in either window could not be placed.
- Fit, May 2016 to December 2020: **-1.1% a year after costs** (+2.2% before costs), Newey-West t -0.30, 2 of 5 years
  up. It does not qualify, nothing is frozen and **the test years were not run**. Idea 377 fails.
