# Crypto round C2 plan: five calendar and reversal setups on Bitcoin

Written and committed before running anything. Same method as C1 ([`METHOD.md`](METHOD.md)): Yahoo's daily
Bitcoin closes (UTC days), long or in cash, positions change at a close, 0.3% a side, fit January 2015 to December
2020, one test January 2021 to November 2026. Rule 3: none of these is built on C1's test result (C1 tested trend
filters; nothing here uses a moving average or a trend).

## The five ideas (crypto ideas 5 to 9)

5. **Weekend:** hold Bitcoin over Saturday and Sunday only (buy at Friday's close, sell at Sunday's close). Often
   said online that crypto rallies or falls on thin weekend trade; we test the long side.
6. **Big drop:** after a day that fell more than 5%, hold for the next 5 days ("buy the dip").
7. **Turn of month:** hold over the last two days and the first three days of each month.
8. **Halving cycle:** hold for 540 days (about 18 months) after each Bitcoin halving, otherwise cash. The halvings were
   on 28 November 2012, 9 July 2016, 11 May 2020 and 19 April 2024 (dates fixed by the protocol, known years ahead).
9. **RSI 2:** buy when the 2-day RSI (Wilder) closes below 10, sell when it closes above 70.

Calendar and halving signals are known in advance; the others use closes up to the signal day. As in C1, the holding
over day t is decided at the close of day t - 2 or earlier and the position changes at the close of day t - 1.

## The bar

9 crypto ideas so far, so the bar is **0.05 / 9 = 0.0056**, with the 6-month block bootstrap and the
1.5-times-costs check. Before costs, buy-and-hold and Indian-tax figures are reported as descriptions.

Qualify on the fit with a Newey-West t of at least 2 and more than half the calendar years up. No grid.
