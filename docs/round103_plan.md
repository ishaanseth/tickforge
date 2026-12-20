# Round 103 plan: high dividend yield

Written and committed before this rule was run on any years, and before its data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Shares that pay a lot of dividends for their price are cheap on a measure that needs no accounts, and dividend yield
is one of the oldest predictors of returns (Fama and French 1988; Litzenberger and Ramaswamy 1979). Studies of Indian
shares find a value premium on book-to-market, which this project cannot measure point in time; dividends and prices
it can. Round 54 (idea 118) used the month a share pays, not how much it pays against its price. This idea did not
come from a result of this project. It is idea 190.

## The bar (METHOD rule 4)

189 tests so far; round 103 adds 1 idea, so **190 tests**, and the bar is **0.05 / 190 = 0.000263**.

## Data

Yahoo's daily chart for each F&O share (`SYMBOL.NS`) with its dividend events, from `query1.finance.yahoo.com`, saved
to `data/div103/` and their md5s to the results. Yahoo adjusts both the closes and the dividend amounts for splits and
bonuses, so their ratio is consistent. Yahoo has no history for shares that were delisted or renamed (about 49 of the
375 F&O symbols); they are left out, which favours survivors on both sides of the book.

## The score (fixed now)

At each monthly expiry day t: the sum of the share's dividends with ex-dates in the 365 days up to day t, over its
Yahoo close on day t (or the last close before it, within 5 days). Only payers are ranked (a yield above zero). Buy
the highest yields and sell the lowest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
