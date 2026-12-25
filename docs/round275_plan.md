# Round 275 plan: buying Sovereign Gold Bonds at a discount before RBI redeems them

Written and committed before any return was computed for this round, under [`METHOD.md`](METHOD.md) (rules 1 to 5).
Nothing has been looked at so far but the layout of NSE's share files (series `GB` lines carry the bond's symbol,
ISIN, close, traded quantity and value, old and new format alike; `GOLDBEES` is series `EQ`), a handful of lines on
three days to check that layout, the list of `GB` symbols with their ISINs and first and last trading days, and the
wording of RBI's press releases on the scheme (read to fix how the redemption price and dates are set). No discount,
no spread to RBI's price and no return has been computed.

One idea: **India idea 380**. Round 276 runs beside it as idea 381, so **N = 381** and the bar is
**0.05 / 381 = 0.000131**, with the 6-month block bootstrap and the 1.5-times-costs check of rule 4.

## Where the idea comes from (METHOD rule 3)

Fresh research on 25 December 2026, written from the scheme's rules before any look at prices. No round has ever used
series `GB`, and **no test-year result shaped the idea**; it is not built on an earlier round's test.

Sovereign Gold Bonds are issued by RBI for the Government of India in units of one gram of gold. They list on NSE
(series `GB`) and trade thinly, often below the value of the gold they stand for. RBI buys them back at its own price:
after five years, on any coupon date (every six months), and in full at eight years. The price RBI pays is the simple
average of IBJA's closing price for 999 gold over a fixed window just before the redemption date (the week, Monday to
Friday, before it in the older releases; the three business days before it in the newer ones). The bondholder also
gets that date's coupon (2.75% a year for the first five tranches, 2.5% after, on the issue price, paid half-yearly).

**Who pays whom.** A holder who wants cash now and does not want to wait for the next redemption window sells on NSE
to whoever will take the bond, at a discount. A buyer who can lodge a redemption request in time collects RBI's price,
so the discount, less costs and the gold risk taken in the meantime, is the buyer's gain. Gold's own move over the
holding is taken out by measuring the bond against a Gold BeES (`GOLDBEES`) holding of the same gold content: in
practice a short position in that ETF (through stock lending) or a gold future; here it is the measuring device.

**Why it may survive.** The bonds are small and illiquid (a few lakh rupees a day in most tranches), the redemption
calendar and the request deadline are a chore, and a fund cannot do it at size.

**Screen (IDEA_METHODS section 3, step 4).** No published after-cost study of this trade exists. A discount of a few
per cent earned over one or two months, a few dozen times a year, with idle capital at zero, gives a small yearly
figure on capital deployed; the 0.5% slippage on a thin bond takes a large share. Run anyway, as the task asks, and
counted either way.

## Data

- **NSE share files** already in `data/nsecm/cm/` (no download). Per day and per `GB` ISIN: close, traded quantity
  and traded value; per day for `GOLDBEES`: close, traded quantity and value. The day's VWAP is traded value over
  traded quantity (`TOTTRDVAL / TOTTRDQTY`, new format `TtlTrfVal / TtlTradgVol`). Cached as
  `data/india/sgb275.pkl`.
- **RBI press releases** (rbi.org.in, allowed by the owner for this round; its disclaimer and website policies page
  was read first and does not bar automated access; fetched once with a generic client name, about one request every
  one to four seconds). The press-release archive was read month by month for January 2015 to December 2026 and every
  release with "Gold Bond" or "SGB" in its title was listed (369); the 348 whose titles concern a price, a tranche,
  a series or a redemption were saved. From them:
  - **redemption releases** (premature and final): release date, price per unit, the issue date(s) of the tranche(s)
    redeemed, and whether the window is a week or three business days;
  - **issue-price releases**: release date, each tranche's nominal value per gram (the first rupee figure), and the
    tranche (year and series);
  - **the tranche table**: each tranche's year, series and issue date, from the "Issue date" mentions in the releases
    and the half-yearly redemption calendars. Six early releases (February 2021 to February 2022) give the tranche
    only by name; their issue dates are taken from that table (2015-I: 30 Nov 2015; 2016-I: 8 Feb 2016; 2016-II:
    29 Mar 2016; 2016-17 Series I: 5 Aug 2016).
  The parsed table is saved as `results/round275/rbi_sgb.json` (source: Reserve Bank of India), the raw pages as a
  cache under `data/india/rbi275/`.
- **Tranche to NSE bond.** NSE's `GB` ISINs run in issue order within each scheme year (`IN0020` + year + serial).
  Series n of a scheme year is the n-th `GB` ISIN of that year in ascending order; the 2015-16 year has three
  tranches (2015-I, 2016-I, 2016-II). Checked before the fit: each bond's first NSE trading day falls after its issue
  date, and the series number in NSE's later bond names (`...SR-<n>`) matches.

## Events (fixed now)

An event is one tranche redeemed by RBI on one date, for which RBI published a redemption-price release (premature
or final) and whose tranche maps to an NSE bond. Its **redemption day** is the coupon date (issue date plus a whole
number of half-years) that falls from 5 days before to 20 days after the release; cash is taken as received on the
last NSE trading day on or before it. A scheduled redemption with no RBI release cannot be priced and is left out
(the release is published for the scheduled date whatever gold does, so this does not pick on outcome).

**Request deadline.** RBI's half-yearly calendars give the last day to lodge a premature-redemption request as ten
calendar days before the coupon date in every row; this rule is used for every event (it is checked against every
calendar row before the fit and any mismatch reported). The **last entry day** is the third NSE trading day before
that deadline (covering T+1 or T+2 settlement and a day to lodge the request). Final redemptions need no request; the
same last entry day is used for them.

**Amendment before the fit (25 December 2026).** The data check read 237 calendar rows: 150 give exactly ten days,
the rest 7 to 13 days (holidays move the date) and one gives the coupon date itself (a misprint). The deadline is
therefore RBI's own date from the latest calendar row for that tranche and coupon date, when that calendar was
published by the fallback last entry day and its date is at least 7 days before the coupon date; otherwise ten
calendar days before the coupon date, as above. Calendars exist only from April 2022, so earlier events keep the
ten-day rule. No return had been computed when this was written.

**Second amendment before the fit (25 December 2026): averaging windows.** The data check compared the window rule
below with the days that 245 redemption releases state ("based on ... the week November 21-25, 2022", "three business
days i.e., ..."). After fixing the reading of the phrase (and of "three working days", which the first reading took for
a week), 7 releases still state days the rule does not give (holiday weeks, a week before the usual one in February
2022 and March 2024 and 2025). A release's window is therefore **the NSE trading days among the days it states**, and
the rule below only where it states none (the 2021 releases before August and the issue-price releases). Where some
window days fall on or before the entry day (possible only under the rule), the hedge is bought back over the window
days after it, and if none remain RBI's price was already struck at entry, so no hedge is put on. No return had been
computed when this was written.

## Signal (point in time)

- **Gold per Gold BeES unit.** For each RBI release j (redemption or issue price), k_j = price_j / mean of
  `GOLDBEES` closes over its averaging window: the NSE trading days from Monday to Friday of the week holding the
  last Friday on or before the release date if the release uses a week, otherwise the last three NSE trading days on
  or before the release date (checked against the dates the releases state). k_t on day t is the mean of k_j over the
  three latest releases dated before day t (strictly earlier dates).
- **Gold value of one bond on day t:** V_t = k_t × `GOLDBEES` close on t.
- **Discount on day t:** D_t = 1 − bond close / V_t, read only on days the bond traded (traded quantity above zero).

## The trade

- **Entry window:** NSE trading days e from L trading days before the redemption day up to the last entry day.
  On the first e in the window where the bond's discount on the day before (t = e − 1, read at that close) is at
  least θ and the bond trades at least ₹2 lakh on e, buy at e's VWAP. One entry per event. This is METHOD rule 1:
  the signal is read at the close of t, the fill is at day t + 1's VWAP.
- **Size:** the smaller of ₹10 lakh and 10% of the bond's traded value on e.
- **Gold hedge (the measure):** at the same time sell q × k_t `GOLDBEES` units at e's `GOLDBEES` VWAP, q being the
  bonds bought; buy them back in equal parts at the `GOLDBEES` VWAP of each NSE trading day of the redemption release's
  averaging window, the same days RBI's price is struck on.
- **Redemption:** on the redemption day the bond is worth RBI's price plus the coupon (half the coupon rate times the
  tranche's nominal issue value). Bought bonds carry the coupon: the buyer holds them on the record date, since the
  request must be lodged with the bonds in hand.
- **Costs.** Bond purchase: 0.5% slippage, ₹20 brokerage, exchange and SEBI fees (0.00297% and 0.0001%) with 18% GST
  on fees and brokerage, stamp duty 0.0001%; no STT on the bonds; nothing on redemption. `GOLDBEES` (a gold ETF, no
  STT): 0.1% slippage and 0.03% brokerage each way, the same fees with GST, stamp duty 0.015% on the buy-back. The cost
  of borrowing `GOLDBEES` to sell it is not modelled (reported as a gap). 1.5 and 2 times costs scale every item,
  the ₹20 included.
- **Daily book.** Each open position is marked to market every NSE day: the bond at its close (its last close when it
  does not trade), the hedge at `GOLDBEES`' close; entry-day marks start from the VWAP fills; the last step goes to
  RBI's price plus coupon. The day's return is the day's rupee P&L over the rupees paid for the bonds of all open
  positions; on days with no open position it is zero. **Monthly returns are returns on capital deployed, with idle
  capital at zero.**

**Grid (pre-registered):** θ ∈ {2%, 3%, 4%} × L ∈ {20, 40} trading days. 6 settings.

## Windows (a deviation, justified)

Premature redemptions started only in February 2021 (the first five-year date of the first tranche), so the usual
2010 to 2020 fit years hold none. **Fit: November 2020 to December 2022** (entries from December 2020); **test:
January 2023 to December 2026** (the share files end on 16 December 2026). Both are fixed now.

## Data check (before the fit; a fail still counts the idea)

- At least **8 events** with a redemption day in the fit window that have, inside the L = 40 window, at least one day
  with a discount reading followed by a day with at least ₹2 lakh traded.
- Every mapped bond's first NSE trading day after its tranche's issue date; series numbers agree with NSE's names.
- `GOLDBEES` shows no split in 2020 to 2026 (no day-on-day close move over 20%).

## Fit and test

- Fit on November 2020 to December 2022. A setting qualifies with a Newey-West t of at least 2 and more than half
  the calendar years up (2020, 2021 and 2022 count as three years; 2020 holds only December entries). The qualifying
  setting with the best fit Sharpe is frozen.
- Before costs on the fit years: a description only.
- The frozen setting runs once on January 2023 to December 2026 and passes only on rule 4. Twice the costs, the two
  halves, the number of events traded and the average discount paid are reported beside it.
- **Tax (reported beside, not in the returns).** Interest is taxed at the holder's slab rate. For an individual, the
  capital-gains exemption on SGB redemption (Income Tax Act section 47(viic)) has been read as covering redemption by
  RBI, early or final, including for bonds bought on the exchange, but this is not settled for secondary-market
  buyers and later Finance Acts may have narrowed it; without it the gain is a capital gain (short-term at slab for
  holdings under a year). The `GOLDBEES` leg's gains and losses are taxed as an ETF's.

## Result (25 December 2026)

- **Data check passed.** 279 redemption events map to an NSE bond (38 in the fit window, 241 in the test window);
  36 of the 38 fit events have a discount reading and a day with ₹2 lakh traded inside the 40-day window. Every
  bond first trades after its issue date and NSE's series numbers agree. 87 of 237 calendar rows are not exactly ten
  days and 7 of 245 releases state other days than the window rule; both led to the amendments above, written before
  the fit. `GOLDBEES` shows no split; the gold factor moves from 114 to 122 units a gram over 2020 to 2026.
- **Fit (November 2020 to December 2022).** θ = 2% with a 40-day lead qualifies: **4.3% a year on capital deployed
  after costs** (7.5% before), Newey-West t 2.51, 3 of 3 years up, 16 trades, 2.2% average per trade. The other five
  settings do not qualify (t 0.5 to 1.8). Frozen: θ = 2%, L = 40.
- **Test (January 2023 to 16 December 2026), run once.** **3.9% a year after costs** (6.6% before), Newey-West t 1.88,
  one-sided p 0.033, bootstrap p 0.047, 4 of 4 years up, 62 trades averaging 2.1% each (bought on average 6.1% below
  RBI's later price, gold hedged). At 1.5 times costs 2.5% a year (p 0.11); at twice costs 1.2% (p 0.28). Halves:
  2.3% (t 1.21) and 5.5% (t 1.59). **It fails rule 4**: p is far above the bar of 0.000131, and the 1.5-times-costs
  check fails too. Idea 380 fails; N is now 381 with round 276.
- **Gaps.** The cost of borrowing `GOLDBEES` (or the basis of a gold future in its place) is not charged; the median
  trade is about ₹70,000, so the book is small whatever its rate.
- **Tax (beside the result).** Interest at slab rate. Whether a secondary-market buyer's gain on redemption by RBI is
  exempt under section 47(viic) is not settled; if not, it is a short-term capital gain at slab rate. The hedge leg's
  gains and losses are taxed as a gold ETF's.
