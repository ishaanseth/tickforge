# Round 129 plan: buying after brokers' upgrades

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 128's
GDELT file and round 10's cache; the news for 2021 to 2026 is downloaded only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Womack (1996) found prices drift up for about a month after brokers' upgrades. Round 128 planned a long-short book on
upgrades against downgrades and stopped at its data check because downgrades in the news were too few; no return was
computed. Upgrades alone were plentiful (a median of 7 and 10 shares a fit period over 30 and 60 days). This round
buys only the upgraded shares. It is built on round 128's data check, which counted news and looked at no returns, so
its fit is real. It is idea 219.

## The bar (METHOD rule 4)

218 tests so far; round 129 adds 1 idea, so **219 tests**, and the bar is **0.05 / 219 = 0.000228**, with the
bootstrap and 1.5-times-costs checks.

## The rule (fixed now)

Round 128's news and timing. At each monthly expiry, the stock futures of shares with an upgrade article in the last W
days and no downgrade are bought in equal rupees from the next close to the next expiry, with round 10's returns and
`side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with the
fit-year beta, frozen. **Grid:** W = 30 or 60 days.

## Data check, fit and test

At least 90% of fit periods must have 3 or more shares for W = 60, or the round stops (W = 30 only if it passes too).
Fit on expiries July 2016 to December 2020; a setting qualifies with a Newey-West t of at least 2, more than half the
years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta; the frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
