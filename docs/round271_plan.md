# Round 271 plan: back to normal trading (BE to EQ) and buying after IPO anchor lock-ins end

Written and committed before any return was computed for this round, under [`METHOD.md`](METHOD.md) (rules 1 to 5).
Nothing has been looked at so far but the share files' layout: every file, old and new format, has a series column
(`SERIES` / `SctySrs`), and files from 2 January 2013 also carry each line's ISIN. A file of January 2010 has 83 BE
lines beside 1,223 EQ lines; one of December 2026 has 174 BE lines. The round reads only NSE's share files already in
`data/nsecm/cm/` (October 2007 to December 2026) and round 5's Nifty file, and downloads nothing.

Two ideas: **India ideas 375 and 376**. 374 India tests so far, so **N = 376** and the bar is
**0.05 / 376 = 0.000133**, with the 6-month block bootstrap and the 1.5-times-costs check of rule 4.

## Where the ideas come from (METHOD rule 3)

Both are the "long shots" of [`IDEA_METHODS.md`](IDEA_METHODS.md) section 4, written from reasoning before any look.
**No test-year result shaped either idea**, and neither is built on an earlier round's test.

### Idea 375: back to normal trading

NSE puts shares under surveillance (price bands, low price, low market value, non-compliance) into series BE, where
every trade must be delivered: no intraday trading and no square-off. When a share leaves surveillance it moves back
to series EQ. Who pays whom: intraday and short-term traders, barred while the share sat in BE, come back on the move;
their buying meets sellers who held through the trade-for-trade period. Why it may survive: the shares are small and
often illiquid, the moves come in NSE's periodic reviews, and the gain, if any, is one most funds cannot hold.

**Closest tested rounds.** None traded a series change. Round 258 traded new listings; rounds 255 to 260 used price
setups. The signal is a dated event, not a score, so no rank correlation is computed (section 3, step 2).

### Idea 376: after the anchor overhang clears

Anchor investors in a main-board IPO are locked in after allotment. Under SEBI's ICDR rules all anchor shares were
locked in for 30 days from allotment; for issues opening from 1 April 2022, half are locked in for 30 days and the rest
for 90 days. Selling is expected around each unlock; the version taught online buys once the overhang has cleared.
Who pays whom: anchor funds that sell to meet their own exits push the price down near the unlock; a buyer who waits
five days after it is paid by any rebound once that selling is done. Why it may survive: the dates are public, but
the IPOs are many, small and short-lived in investors' attention.

**Note against the task's wording.** The task gives unlocks at 30 and 90 days for every IPO from 2013. Before April
2022 there was no 90-day anchor unlock (all anchor shares were free at 30 days), so a day-90 event in 2013 to early 2022
would have no anchor selling behind it. This plan therefore uses the day-30 unlock for every IPO and the day-90 unlock
only for IPOs listed from 11 April 2022 (an issue opening on 1 April 2022 lists about six trading days after it
closes). This is fixed now, before any return is computed. In the fit years only day-30 events exist.

**Closest tested rounds.** Round 258 (riding a strong first day, days 1 to 20 after listing) and round 206 (the number
of new listings as a market signal). This round's holding starts 35 calendar days or more after allotment, after
round 258's longest window ends, and it takes every listing, not only strong ones.

**Screen (section 3, step 4).** No published after-cost Sharpe exists for either idea in India. Studies of US lock-up
expiries find an abnormal return of about −1% to −2% around the unlock and little afterwards, and a long-only book of
small shares carries most of the market's swings, so the halved Sharpe is likely well under the bar's 1.5. Both ideas
are run anyway, as the task asks, and counted either way.

## Data (from each day's file only)

One pass over every share file records, per day, which symbols had an EQ line and which a BE line, with each BE
line's close and previous close, and (from 2 January 2013) each line's ISIN. Cached as `data/india/series271.npz`.

**Daily returns of a held share.** If the share has an EQ line that day, its return is round 250's split-adjusted
close-to-close return (moves beyond ±40% in log terms set to zero, as in rounds 250 to 258). If it has only a BE line,
the return is that line's close over its previous close, with the same ±40% rule. With neither, the day's return is
zero (not traded).

### Events of idea 375

A symbol has a BE-to-EQ event on day t when all of these hold:
- day t's file has an EQ line for it, and the day before's file had none;
- since its last EQ line before t (or its first line in any file), it had **at least 20 BE lines** and no EQ line;
- one of its BE lines is in one of the 5 files before day t.

Day t is a signal known at day t's close. Events from January 2010 on (the files start in October 2007, so a 20-day
BE history exists well before then; 2010 is the usual India fit start).

### Events of idea 376

- A listing is the first line of a company ISIN (starting INE) in series EQ or BE, when that ISIN has not appeared
  in any series in any earlier file since 2 January 2013 and its symbol has not appeared in any earlier file since
  October 2007. Days from 2 January to 30 June 2013 only build the list of ISINs already seen (as round 258).
  BE is included because smaller main-board IPOs list in trade-for-trade first; SME series (SM, ST) are left out.
- Main board with anchors: at least ₹10 crore traded on the listing day (round 258's floor), as a stand-in for an
  issue large enough to have had an anchor book; NSE's files do not say which issues had one. Demergers and other
  listings without an issue that pass this floor cannot be told apart and stay in.
- **Allotment day is approximated as the trading day 2 files before the listing day** (allotment on T+4 and listing
  on T+6 under the old timetable, T+1 and T+3 under the new one: two trading days apart in both).
- Unlock days: the first file day on or after allotment + 30 calendar days; and, for listings from 11 April 2022, the
  first file day on or after allotment + 90 calendar days.
- Each unlock is one event. Its trade buys at the close of the 5th file day after the unlock day.

## The book (both ideas)

- Idea 375 buys each event at the close of day t + 1 (rule 1). Idea 376 buys at the close 5 file days after the unlock
  day (the dates are known in advance). Each position is sold at the close H file days after its purchase.
- Long only. Capital is split equally among the positions open on each day; the book is in cash (zero return) when
  none is open. A day's return is the mean of the open positions' returns.
- Costs as round 258's delivery trades: stamp duty 0.015% on the buy, STT 0.1% on the buy and on the sale, exchange
  0.00297%, SEBI 0.0001% and brokerage 0.01% each side with GST, and slippage of 0.1% each side. The buy side is taken
  off the position's first held day and the sale side off its last, so each position pays its own round trip.
  1.5 times costs scales all of these.
- A month's return is the sum of its days. Before costs is reported as a description.
- Nifty buy-and-hold over the same days: the Nifty 50 index close-to-close return (round 5's file) on the days the book
  is invested, summed by month and summarised the same way. A description only.

**Grid:** H of 10 or 20 file days, for each idea separately. 2 settings per idea, 4 in all, 2 counted ideas.

## Data check (before any fit)

- Idea 375: at least 40 events in the fit years.
- Idea 376: at least 40 unlock events in the fit years.

An idea whose check fails is still counted and is not fitted.

## Fit and test

- **Idea 375** fits on January 2010 to December 2020. **Idea 376** fits on July 2013 to December 2020 (the first IPOs
  the ISIN rule can find; anchor books date from 2009, and 2013 is when the files carry ISINs).
- A setting qualifies with a Newey-West t of at least 2 and more than half the calendar years up; per idea, the best
  qualifying Sharpe ratio is frozen. An idea with no qualifying setting stops there.
- Each frozen setting runs once on January 2021 to November 2026 and passes only on rule 4 (bar 0.000133). Twice the
  costs and the two halves of the test are reported beside it.

Code: [`scripts/round3/r271.py`](../scripts/round3/r271.py); tests:
[`tests/test_round271.py`](../tests/test_round271.py); results in `results/round271/`.
