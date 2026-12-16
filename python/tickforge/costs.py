"""Trading costs on Nasdaq for the sample days (2019 to early 2020), per share.

Sources (checked Dec 2026):

* Taking liquidity: $0.0030 per share, the Nasdaq charge for removing liquidity and
  the cap on access fees under Reg NMS Rule 610(c).
* Maker rebate for displayed orders in Nasdaq-listed (Tape C) stocks depends on the
  member's monthly volume. The top tier was $0.00305 for members adding more than
  1.50% of consolidated volume (SEC release 34-87708, Exhibit 5, 2019). Lower tiers of
  $0.0015 and $0.0020 are the Nasdaq Tape C credits cited in NYSE's 2019 fee filings.
  A strategy that trades a few thousand shares a day would sit near the bottom; the
  top tier is the best case for a large firm.
* SEC Section 31 fee on sales: $13.00 per million dollars through 15 Apr 2019, $20.70
  from 16 Apr 2019 to 17 Feb 2020 (SEC press releases 2019-30 and 2020-7).
* FINRA Trading Activity Fee on sales: $0.000119 per share, the 2019 rate as we
  understand it; not checked against a 2019 FINRA document (today's rate is $0.000166).

Round 2 adds later days and the auctions:

* Section 31 for later days: $5.10 per million for fiscal 2021 (SEC press release
  2021-36), $0 from 14 May 2025 (fee rate advisory 2025-2) and $20.60 from 4 Apr 2026
  (fee rate advisory 2026-2).
* FINRA TAF after 2021: $0.000200 per share, above any published rate, to be safe.
* Closing cross: $0.0016 per share, the highest tier of Nasdaq's price list for
  market-on-close and limit-on-close orders. Opening cross: $0.0015 per share.
"""

from __future__ import annotations

TAKER_FEE = 0.0030
REBATE_TIERS: dict[str, float] = {
    "none": 0.0,
    "low": 0.0015,
    "mid": 0.0020,
    "top": 0.00305,
}
TAF_PER_SHARE = 0.000119
CLOSE_CROSS_FEE = 0.0016
OPEN_CROSS_FEE = 0.0015


def sec_fee_rate(date: str) -> float:
    """Section 31 rate in $ per $ of sales for an MMDDYYYY date."""
    ymd = date[4:] + date[:4]
    if ymd < "20190416":
        return 13.00e-6
    if ymd < "20200218":
        return 20.70e-6
    return 22.10e-6


def sec_fee_rate_iso(day: str) -> float:
    """Section 31 rate in $ per $ of sales for a YYYY-MM-DD date in the round-2 sample."""
    if day < "2021-01-01":
        return sec_fee_rate(day[5:7] + day[8:10] + day[:4])
    if day < "2022-01-01":
        return 5.10e-6
    if "2025-05-14" <= day < "2026-04-04":
        return 0.0
    if day >= "2026-04-04":
        return 20.60e-6
    raise ValueError(f"no Section 31 rate recorded for {day}")


def taf_per_share(day: str) -> float:
    """FINRA trading activity fee per share sold for a YYYY-MM-DD date."""
    return TAF_PER_SHARE if day < "2022-01-01" else 0.000200
