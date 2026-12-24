# Paper rule: Nifty's expiry-day straddle at 11:00, only when it is dear

**This rule has not been tested and has passed nothing.** It goes straight to paper because it was written after round
262's result on the same days ([`screens_24dec2026.md`](screens_24dec2026.md)). Its two constants come from June 2021 to
December 2023 only. The record counts from the first expiry of January 2027. Nothing here places an order.

On each day the current weekly Nifty contract expires:

1. **Morning variance.** From the Nifty 50 index at 9:15, 9:20, ... 11:00, add up the squared 5-minute log returns. Call
   it V.
2. **Forecast move.** s = index at 11:00 × √(1.527 × V). The 1.527 is how much variance the rest of the day had for each
   unit in the morning, over June 2021 to December 2023.
3. **Fair price.** With K the strike nearest the index (a multiple of 50) and g = index − K, the straddle's fair price
   is g × erf(g / (s√2)) + 2s × φ(g / s), φ being the normal density. When g is near 0 it is about 0.8 × s.
4. **Sell or skip.** At 11:00 add the call's and the put's bids at strike K. If the sum is above the fair price, sell one
   lot of each on paper at those bids. Otherwise write "skipped".
5. **Close** both at 15:20 at the asks. There is no stop, so the loss is not capped.
6. **Write down** every expiry, skipped ones too: date, index at 11:00, K, V, fair price, both bids, both exit asks,
   points and rupees after Kite's charges. For a skipped day, write the prices anyway, so that the record shows whether
   skipping helped.

The record judges two things: the points earned after charges, and whether the days sold did better than the days
skipped. If they did not, this is only round 262's straddle under another name.
