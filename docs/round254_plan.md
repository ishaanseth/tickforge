# Round 254 plan: switching to an ETF that trades cheap against others tracking the same thing

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It reads only round 250's panel of NSE's share files (`data/india/ohlc250.npz`) and
downloads nothing. Every trade is at a close (rule 1); no trade uses an opening price.

## Where the idea comes from (METHOD rule 3)

Petajisto (2017, "Inefficiencies in the pricing of exchange-traded funds") found that ETF prices stray from their
holdings' value and come back, and that a switch between ETFs that hold the same thing, buying the one that trades
cheapest against its peers, earned money before costs. India lists many ETFs on the same index or on gold, several
of them thinly traded. No earlier round traded ETFs against each other: round 56's idea 120 switched between ETFs on
different assets by momentum. My own addition is to find each ETF's peers from prices alone, so no list made today is
used. Nothing here was chosen from a test-year result. So this is **idea 344**, with a real fit.

## The bar (METHOD rule 4)

343 tests so far; round 254 adds 1, so **344 tests**, and the bar is **0.05 / 344 = 0.000145**, with the 6-month block
bootstrap and the 1.5-times-costs check.

## Families (each day t, from files up to day t)

- Four leaders, the oldest and most traded ETF of each kind: NIFTYBEES (Nifty 50), JUNIORBEES (Nifty Next 50),
  BANKBEES (Bank Nifty) and GOLDBEES (gold).
- A daily return is the close over NSE's previous close; a move beyond ±40% in log terms is missing (a split).
- A security joins a leader's family on day t if it has a close on at least 110 of the last 120 file days, its daily
  returns over those days have a correlation of at least 0.98 with the leader's, and its median rupees traded over the
  last 60 days is at least ₹25 lakh. A security that would join two families joins the one it correlates with most.

## Signal

For member X of leader L, D(t) is the sum of X's daily log returns less L's over all days both have one, and
z(t) = D(t) less the median of D over the last 60 file days: how much cheaper (negative) or dearer X is against L than
it has usually been.

## The book (one sleeve per family)

- A sleeve holds its leader unless it holds a member. When it holds the leader and on day t some member has
  z(t) ≤ −θ, it sells the leader and buys the member with the lowest z at the close of day t + 1.
- When it holds a member and on day t that member's z(t) ≥ 0, or it has been held 20 file days, or it has left the
  family, the sleeve sells it and buys the leader back at the close of day t + 1.
- A sleeve's daily return is its holding's return less the leader's (zero while it holds the leader), after costs on
  switching days. The book is the mean of the sleeves that exist that day; a month is the sum of its days.
- Costs per rupee, today's delivery charges: buy, stamp duty 0.015%; sell, STT 0.001%; each side exchange 0.00297%,
  SEBI 0.0001%, brokerage 0.01%, GST 18% on those three, and slippage of 0.02% for a leader or 0.10% for a member.

**Grid:** θ of 0.5% or 1.0%. 2 settings, one idea.

## Data check (before any fit)

On at least 90% of the fit-year file days, at least two families have at least one member.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best qualifying Sharpe ratio is frozen.
- Before costs on the fit years: a description only.
- The frozen setting runs once on January 2021 to November 2026 and passes only on rule 4.
