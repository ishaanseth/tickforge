# Fund test plan: state-gated momentum with real fund prices

Written and committed before any fund prices were downloaded.

## Why this test

Round 4's closest rule, state-gated momentum (idea 17, frozen as G 36, N 63), earned 3.5% a year after costs on 2007 to 2026 (one-sided p 0.016). Its verdict turns on an assumed cost of 0.5% a month for holding the momentum factor: at half that cost it would have passed, at double it loses money. Real fund prices already include the fund's fees and its own trading, so running the same rule on funds replaces the guess with what an investor actually got.

## What this test can and cannot settle

- It can settle the cost question: whether the rule still makes money when the momentum leg is a real fund.
- It cannot give new evidence that the signal works. The fund only exists from 2015, and those years were already in round 4's test. If the rule passes here, the case for it is the round 4 result plus a cost that holds up, not a new out-of-sample win.

## The funds

- **Momentum leg:** iShares MSCI International Momentum Factor ETF (IMTM), which holds developed-market stocks outside the US with high recent momentum, from its first trading day in 2015.
- **Market leg:** iShares MSCI EAFE ETF (EFA), developed markets outside the US and Canada, from 2001.
- **Prices:** daily closes adjusted for dividends and splits, from Yahoo Finance's chart service. Fund fees are already in these prices.

French's momentum factor is long winners and short losers. A fund only holds winners, so the closest tradeable version of the factor is **long IMTM and short EFA** in equal dollar amounts. IMTM also holds Canadian stocks and EFA does not, which the write-up will note.

## The rule, unchanged except for what it holds

- At each month end, hold the IMTM minus EFA spread only if EFA's return over the past 36 months is positive (G 36). The frozen rule gated each of three regions separately; with one fund pair there is one gate.
- Size the spread to 10% volatility a year from its past 63 trading days (N 63), capped at 2 times.
- Weights are chosen from prices up to the month end's close and held from the next day.
- **Costs beyond the funds' own fees:** 5 bps of each dollar traded in each fund, and 0.25% a year to borrow EFA for the short.
- The test runs from the first month end with 63 days of IMTM prices to the last month end in the download.

## The bar

One pre-registered test of one rule: a positive mean monthly return, money made in more than half the calendar years, and a one-sided Newey-West p-value (6 lags) below 0.05. The write-up will also say whether it clears round 4's 0.05 / 18 = 0.0028.

The write-up will also show, as description only, the round 4 rule's French-factor returns over the same months, how closely the two track each other, and the gap between them, which is the real cost of the momentum leg compared with the assumption.
