# Round 35 plan: shares added to the Nifty 50

Written and committed before any share return was looked at around an index change. NSE Indices' press releases were downloaded to read the dates and names only.

## Why this round

When a share is added to the Nifty 50, every fund that tracks the index has to buy it at the close before the change takes effect, whatever the price (Shleifer 1986). NSE Indices announces the change two to six weeks ahead, so a trader who buys after the announcement and sells to those funds at that close may be paid for supplying the shares. The effect is known to have shrunk in the US as it became well known, so this round has low odds, and with about 2 to 4 additions a year its power is low.

## The goal and the bar

Rounds 1 to 34 made 98 tests. Round 35 adds 1 idea, so **99 tests**, and a frozen rule passes only if, on the test years (2017 to 16 December 2026):

- its mean monthly return beyond Nifty is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 99 = 0.000505**.

## Data

- Round 8's share price panel (NSE's daily share files, 2007 to 16 December 2026, with its split adjustments and cleaned returns), its stock costs at 2026 rates, and round 5's Nifty futures costs. Fit years 2009 to 2016 and test years 2017 on, as in round 8.
- New: NSE Indices' press release list (`www.niftyindices.com/press-release`) and the notices it links whose titles mention a change, replacement, inclusion, exclusion, revision, review or merger, from 2007 to 16 December 2026 (fixed income, SME and IPO indices left out), saved in `data/niftyidx/` with their md5s. 666 notices.
- **Additions.** A notice's section for the Nifty 50 is the one headed "Nifty 50", "NIFTY 50 Index", "CNX Nifty Index" or "S&P CNX Nifty Index" (the index's names over the years). Its additions are the rows of the table after "being included" or "will be included". The announcement date is the notice's date on the press release list; the effective date is the first date after "effective from" or "w.e.f." in the notice.
- Five notices are scanned pictures with no text. Four of them are about other indices. The fifth (23 August 2021, the semi-annual review) was read by eye: its review section starts with the Nifty Next 50 and makes no change to the Nifty 50. No addition is entered by hand.
- **Note added with the code, 18 December 2026, before any return was read:** the September 2009 notice that moved a review's date gives the new date as "the effective date of the above changes would be", so that wording is read too. Notices from 2017 split their table header over three lines ("Sr.", "Company Name Symbol", "No."), which the reader skips.
- **The same share announced again** before it joins (a notice that changes the date, as in September 2009 and March 2020) is one addition: the first announcement date and the latest notice's effective date.
- **Symbols.** Notices from 2012 on give each share's symbol. Older ones give names only; a name is matched to a symbol through any notice that prints both, after lower-casing and dropping punctuation and "Limited"/"Ltd". A symbol is matched to round 8's panel through that day's NSE share file, as rounds 10 and 19 did. Unmatched additions are dropped and counted.
- **A share must have traded before.** An addition counts only if the share has a close on at least 60 of the 80 trading days before the announcement, and on the entry and exit days. This drops shares that list on the day they join, such as a company split off from an index member.

## The rule

99. **Buy the additions**: buy each added share at the close of the first trading day after its announcement (notices are often published after the close), and sell it at the close of exit day X, against a short Nifty position of the same value. Grid: X = the last trading day before the effective date (the close at which index funds buy), or the trading day before that (2 points). The book holds the open additions in equal shares of capital each day, flat otherwise. Costs on each entry and exit: round 8's stock costs and round 5's Nifty futures costs. An addition whose entry day falls after its exit day is dropped and counted.

## Fit, freeze and test

- **Fit:** a point qualifies with a Newey-West t of at least 2 on monthly returns beyond Nifty over 2009 to 2016 and more than half of those years up. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** 2017 to 16 December 2026, used once, only if a point is frozen.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs, and 2017 to 2021 and 2022 on separately.

## Data check, before the fit

The additions per year, how many were placed in the panel, and every addition with its dates and symbol, so they can be read against NSE Indices' own record. **The check fails** if fewer than 10 additions are placed in either the fit or the test years, or if more than 10% of the additions in either can't be placed. Any fix is a committed amendment before the fit.

## Amendment after the first data check (18 December 2026, before any return was read)

The first check failed: 3 of the 29 additions announced in the fit years could not be placed (10.3%, over the 10% limit). One is Reliance Capital in January 2009, announced five days before it joined, so its entry falls after its exit under the rule; that drop stands. The other two are names that no later notice prints with a symbol: Infrastructure Development Finance Co. (2009) and Sesa Goa (2010). They are entered by hand as IDFC and SESAGOA, each found in NSE's share file on its announcement day. Reliance Petroleum (2007) is before the fit years and stays unmatched. The first check's output is kept as `results/round35/data_check_first.json`.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Gross run on fit years (description only).
6. One test, if anything is frozen.
7. Write-up.

## Reference

Shleifer, A. (1986). Do demand curves for stocks slope down? *Journal of Finance* 41(3), 579-590.
