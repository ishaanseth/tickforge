# Next rounds

The search restarted on 18 December 2026, when the repo went public and GitHub Actions ran again. Rounds 31 to 62 are done, and round 62's four-part book passed its one test. The next step for it is paper trading with real quotes, not more searching on the same data. The state of play and the lessons so far are in [`docs/SUMMARY.md`](docs/SUMMARY.md).

## Setting up a fresh machine

1. **Data.** Restore the downloaded data instead of fetching it again (about 3.4 GB, mostly NSE's own files):

   ```
   (cd /mnt/project-files/tickforge-data && sha256sum -c SHA256SUMS)
   mkdir -p data && cat /mnt/project-files/tickforge-data/india-data.tar.part-* | tar -xf - -C data
   ```

   The first line checks each part against the checksums saved with it. `cat` joins the parts in order and `tar -xf - -C data` unpacks them into `data/`, caches included, so no round has to rebuild them. If the parts are gone, `make data-india data-india6 data-nseopt data-nsecm data-nsefo data-nseoi` fetches everything again from `query1.finance.yahoo.com` and `nsearchives.nseindia.com`; NSE's archive is slow, so allow a few hours.
2. **Check the machine.** `make build && ruff check python tests scripts && mypy python scripts tests && python -m pytest -q` should pass every test.
3. **Data through December 2026.** The NSE files run to 16 December 2026. Leave them there: the test years of every round below end where rounds 10 to 31 ended, so no result moves when new days arrive.
4. **Before planning an idea, check it is new.** Every idea so far is numbered in the README's tables; `grep -oE "^\| [0-9]+\. [^|]+" README.md` lists them. Two of the first drafts of this plan repeated earlier ideas (see the correction below).

## The rules every round keeps

- Plan committed before any code runs on the data; amendments only before the fit, each in its own commit.
- Every idea counts toward the bar, tested or not. Round 31 was idea 95; round 32 is idea 96, so its bar is **0.05 / 96 = 0.000521**, and so on.
- A rule passes only with a positive mean beyond the market on the test years, more than half its years up, and a one-sided Newey-West p (6 lags) below the bar. The bar is not loosened.
- Today's Indian costs, as in rounds 5 and 10. Twice the costs is always reported.
- Commits as Ishaan Seth with `ishaanseth@users.noreply.github.com`.

## The next rounds, in order

Correction, 18 December 2026: the first version of this table planned the day before a market holiday as round 32, but round 5 already tested it (idea 23, 0 of 4 grid points qualified), and planned industry momentum, which is too close to round 6's sector momentum (idea 34). Both are dropped. Round 31's plan also said no round had used the 52-week high; rounds 6 (idea 38, sectors) and 8 (idea 52, buy-only shares) had, on other books.

| Round | Idea (number) | Machine | Fit / test | Data | New site needed |
|---|---|---|---|---|---|
| 31 (done) | 52-week high (95) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 8 share files, round 10 cache | None |
| 32 (done, data check failed) | Option volatility term structure (96) | Round 12's delta-hedged straddles | 2016-20 / 2021-26 | Round 9's F&O files | None |
| 33 (done) | Pre-Fed-announcement drift on Nifty (97) | Round 5's Nifty futures | 2007-16 / 2017-26 | Round 5 Nifty data, Fed meeting dates | `www.federalreserve.gov` (allowed) |
| 34 (done) | RBI policy days on Bank Nifty (98) | Round 5's index futures | 2011-18 / 2019-26 | Round 5 data, RBI policy dates | `www.rbi.org.in` (allowed) |
| 35 (done) | Nifty 50 additions (99) | Round 8's share baskets against Nifty | 2009-16 / 2017-26 | Round 8 share files, index change dates | `www.niftyindices.com` (allowed) |
| 36 (done) | Shares entering the F&O ban (100) | Round 35's share book against Nifty | 2009-16 / 2017-26 | Round 8 share files, NSE ban lists | None (`nsearchives` already allowed) |
| 37 (done) | Nifty 50 deletions (101) | Round 35's share book against Nifty | 2009-16 / 2017-26 | Round 8 share files, round 35's notices | None |
| 38 (done) | Long-term losers (102) | Round 8's monthly baskets against Nifty | 2010-16 / 2017-26 | Round 8 share files | None |
| 39 (done) | Long-term winners (103), chosen after round 38 | Round 8's monthly baskets against Nifty | 2010-16 / 2017-26 | Round 8 share files | None |
| 40 (done, data check failed) | After a split or bonus (104) | Round 35's share book against Nifty | 2009-16 / 2017-26 | Round 8 share files and Yahoo split events | None |
| 41 (done) | Dear stock futures against their share (105) | Round 10's long-short futures book | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | None |
| 42 (done) | Cheap stock futures against their share (106), chosen after round 41 | Round 10's long-short futures book | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | None |
| 43 (done) | Futures trading against share trading (107) | Round 10's long-short futures book | 2016-20 / 2021-26 | Round 9 F&O files, round 8 share files | None |
| 44 (done) | Cheap against dear futures, gap at the trading close (108), chosen after round 42 | Round 10's long-short futures book | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | None |
| 45 (done) | Nifty Next 50 additions (109) | Round 35's index-change book | 2009-16 / 2017-26 | Round 35 notices, round 8 share files | None |
| 46 (done) | Residual momentum (110) | Round 8's long-against-Nifty book | 2009-16 / 2017-26 | Round 8 share files | None |
| 47 (done) | Residual momentum in stock futures (111), chosen after round 46 | Round 10's long-short futures book | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | None |
| 48 (done) | Pairs trading in stock futures (112) | Distance method, six monthly portfolios | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | Frozen n = 10, failed the test |
| 49 (done) | Residual reversal in stock futures (113) | Round 10's book, residual one-month reversal | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | Nothing qualified on the fit |
| 50 (done) | Four stock-futures signals combined (114) | Average rank of rounds 15, 47 and 49's scores | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | Frozen N = 20, failed the test |
| 51 (done) | Selling index options on their last day (115) | One-day short straddles before each weekly expiry | to 2020 / 2021-26 | Round 9 option cache | Nothing qualified on the fit |
| 52 (done) | Plain momentum in stock futures (116) | Round 10's book, twelve-month momentum | 2016-20 / 2021-26 | Round 10 cache | Data check failed (short history); nothing qualified |
| 53 (done) | Rotating among the futures signals (117) | Hold signals whose recent returns were positive | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | Nothing qualified on the fit |
| 54 (done) | Dividend month (118) | Buy futures of shares that paid a dividend in the same window a year earlier, against Nifty futures | 2016-20 / 2021-26 | Round 10 cache, Yahoo dividend dates | Failed the data check (too few payers in a quarter of months); nothing qualified on the fit |
| 55 (done) | Weights learned from past months (119) | Four futures signals weighted by the mean of past cross-sectional slopes | 2016-20 / 2021-26 | Round 10 cache, round 8 share files | Nothing qualified on the fit |
| 56 (done) | Dual momentum among ETFs and gold (120) | Hold the best of four NSE ETFs by past return if it beats cash | 2008-16 / 2017-26 | Yahoo ETF prices | Best fit t 1.90; nothing qualified |
| 57 (done) | Toward max pain (121) | Index futures toward the max pain strike, 1 or 3 days before each option expiry | 2016-20 / 2021-26 | Round 9 F&O files, round 5 index | Nothing qualified; on the last day the index moved away from max pain (t −3.88) |
| 58 (done) | Away from max pain (122) | Round 57's day-before setting reversed, frozen and tested once | seen / 2021-26 | Round 57's cache | Did not pass: 0.3% a year after costs (t 0.16), 3.7% before them, up every year |
| 59 (done) | Stocks and max pain (123) | Long-short stock futures toward or away from each share's max pain, 1 or 3 days before the monthly expiry | 2016-20 / 2021-26 | Round 9 F&O files | Nothing qualified; away on the last day made 6.6% a year before costs (t 4.07), 2.8% after (t 1.74) |
| 60 (done) | Away from max pain, fewer shares (124) | Round 59's away book with 5, 10 or 20 shares a side | seen / 2021-26 | Round 59's cache | Nothing qualified; every book made about 6.5% a year before costs, so fewer shares only added noise |
| 61 (done) | The month's winners, last day (125) | Long the month's winning stock futures, short its losers, on the day before the monthly expiry | seen / 2021-26 | Round 10's caches | Nothing qualified; 8.0% a year before costs, 4.1% after (t 1.50) with 20 a side |
| 62 (done) | Four weak edges held together (126) | Rounds 12, 59, 61 and 56 in one book, weighted by fit-year volatility | seen / 2021-26 | Earlier rounds' caches | **Passed**: 5.9% a year after costs, Sharpe 1.70, p 0.0003 against 0.0004, 6 of 6 years up; fails at twice the costs (p 0.17) |
| 63 (done) | Implied volatility changes (127) | Round 10's long-short stock futures, traded at the next close | 2016-20 / 2021-26 | Round 10's caches | Nothing qualified; best before costs 8.5% a year (t 1.12) |
| 64 (done) | Realised less implied volatility (128) | Round 10's long-short stock futures, traded at the next close | 2016-20 / 2021-26 | Round 10's caches | Qualified (15.5% a year, t 2.14); test lost 6.1% a year, fails |
| 65 (done) | Low idiosyncratic volatility (129) | Round 10's long-short stock futures, traded at the next close | 2016-20 / 2021-26 | Round 10's caches | Qualified (35.3% a year, t 2.18); test lost 3.6% a year, fails |
| 66 (done) | Momentum, lottery, 52-week high (130-132) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | NSE F&O files from 2010 | Only the 52-week high qualified; test 12.7% a year, p 0.061, fails |
| 67 (done) | Put skew, futures carry (133-134) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | Round 66's caches | Nothing qualified; carry 4.0% a year before costs (t 0.98) |
| 68 (done) | Put-call ratio, frog in the pan (135-136) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | Round 66's caches | Nothing qualified; frog in the pan t 1.10 |
| 69 (done) | Seasonality, long-term reversal (137-138) | Round 10's long-short stock futures, fitted on 2013-20 | 2013-20 / 2021-26 | Round 66's caches | Nothing qualified; long-term losers lost 28% a year (t −3.5) |
| 70 (done) | Futures volume shock, open-interest growth (139-140) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | Round 66's caches | Nothing qualified; volume shock t 1.64 |
| 71 (done) | Residual and intermediate momentum (141-142) | Round 10's long-short stock futures, fitted on 2011-20 | 2011-20 / 2021-26 | Round 66's caches | Nothing qualified; residual momentum t 1.77 |
| 72 (done) | Downside beta, coskewness (143-144) | Round 10's long-short stock futures, fitted on 2011-20 | 2011-20 / 2021-26 | Round 66's caches | Nothing qualified; high downside beta lost 26% a year (t −3.2) |
| 73 (done) | Basis momentum (145) | Round 10's long-short stock futures, fitted on 2011-20 | 2011-20 / 2021-26 | Round 66's caches | Nothing qualified; t 1.01 at best |
| 74 (done) | Price acceleration, return skewness (146-147) | Round 10's long-short stock futures, fitted on 2011-20 | 2011-20 / 2021-26 | Round 66's caches | Nothing qualified |
| 75 (done) | Futures churn, news-day drift (148-149) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | Round 66's caches | Nothing qualified; churn score mixed contracts with shares |
| 76 (done) | Dear against cheap (150) | Round 10's long-short stock futures, chosen from round 75's fit | 2010-20 / 2021-26 | Round 66's caches | Fit 24.0% a year (t 3.69); test lost 6.2% a year, fails |
| 77 (done) | Put-call ratio, open-interest build-up, rollover (151-153) | Nifty and Bank Nifty near futures, traded at the next close | 2010-20 / 2021-26 | NSE F&O files from 2010 | Nothing qualified; put-call ratio t 1.76 |
| 78 (done) | Weekly reversal, residual weekly reversal (154-155) | Long-short stock futures rebalanced every 5 or 10 days | 2010-20 / 2021-26 | Round 66's caches | Nothing qualified; losers kept losing (t −3.4 to −4.3) |
| 79 (done) | FII long share, its change, clients read the other way (156-158) | Round 77's Nifty near future, traded at the next close | 2012-20 / 2021-26 | NSE participant open interest files | Nothing qualified; fading clients backwards (t −3.78) |
| 80 (done) | Following clients (159), chosen from round 79's fit | Round 79's Nifty book | 2012-20 / 2021-26 | Round 79's files | Fit 11.6% a year (t 2.40); test lost 7.0% a year, fails |
| 81 (done) | Option to share trading, put to call trading (160-161) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | NSE F&O files from 2010, round 8's share files | Nothing qualified; put to call backwards (t −2.05) |
| 82 (done) | Price delay, steady trading (162-163) | Round 10's long-short stock futures, fitted on 2011-20 | 2011-20 / 2021-26 | Round 66's caches, round 81's share turnover | Nothing qualified; best t 0.98 |
| 83 (done, data check failed) | New to the F&O segment (164) | Short new stock futures against the market | 2010-20 / 2021-26 | Round 66's caches | Only 63% of periods had 3 entrants; nothing fitted |
| 84 (done) | Variance risk premium (165) | Round 77's Nifty near future, traded at the next close | 2010-20 / 2021-26 | Round 5's India VIX, round 77's cache | Nothing qualified; t 0.20 |
| 85 (done) | Put skew, inverted term structure (166-167) | Round 77's Nifty near future, traded at the next close | 2011-20 / 2021-26 | NSE F&O files from 2010 | Nothing qualified; best t 0.91 |
| 86 (done) | Oil, the dollar (168-169) | Round 77's Nifty near future, traded at the next close | 2010-20 / 2021-26 | Yahoo Brent and dollar index | Nothing qualified; mostly backwards (t −2.69) |
| 87 (done) | Signed rollover, signed build-up (170-171) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | Round 66's caches | Nothing qualified; build-up t 1.56 |
| 88 (done) | Learned combination of 28 scores (172) | Ridge or boosted trees refitted monthly on 36 past months | 2014-20 / 2021-26 | Caches of rounds 66, 81, 82 | Nothing qualified; trees 15.6% a year but t 1.34 |
| 89 (done) | Last fortnight's winners (173), chosen from round 78's fit | Round 10's long-short stock futures | 2010-20 / 2021-26 | Round 66's caches | Nothing qualified even as a formality; t 0.47 |
| 90 (done) | Fading a rich futures premium (174) | Round 77's Nifty and Bank Nifty near futures | 2011-20 / 2021-26 | Round 5's index files, round 77's cache | Nothing qualified; t 0.94 |
| 91 (done) | Average correlation (175) | Round 77's Nifty near future, traded at the next close | 2011-20 / 2021-26 | Round 66's and round 77's caches | Nothing qualified; t 0.92 |
| 92 (done) | Light open interest (176) | Round 10's long-short stock futures, fitted on 2010-20 | 2010-20 / 2021-26 | Round 66's caches, round 81's share turnover | Nothing qualified; under 1% a year before costs |
| 93 (done) | Following foreign flows (177) | Round 77's Nifty near future, read monthly | 2010-20 / 2021-26 | NSDL monthly FPI flows | Nothing qualified; following net buying backwards (t −1.99) |
| 94 (done) | News tone, conflict (178-179) | Round 77's Nifty near future, traded at the next close | 2014-20 / 2021-26 | GDELT daily events from 2013 | Nothing qualified; all lost after costs |
| 95 (done) | US 10-year yield (180) | Round 77's Nifty near future, traded at the next close | 2010-20 / 2021-26 | Yahoo's ^TNX closes | Nothing qualified; both settings lost after costs |
| 96 (done) | Wikipedia attention (181-182) | Round 10's long-short stock futures, traded at the next close | 2016-20 / 2021-26 | Wikipedia page views via BigQuery | Nothing qualified; buying attention shocks lost (t −2.18) |
| 97 (done) | GDELT company news (183-184) | Round 10's long-short stock futures, traded at the next close | 2016-20 / 2021-26 | GDELT GKG via BigQuery | Nothing qualified; rising tone lost (t −2.17) |
| 98 (done) | Fading retail enthusiasm (185) | Round 10's long-short stock futures, traded at the next close | 2016-20 / 2021-26 | Rounds 28, 96 and 97's data | Nothing qualified; t 1.03 even in-sample |
| 99 (done) | Moves with and without news (186) | Round 10's long-short stock futures, traded at the next close | 2016-20 / 2021-26 | Round 97's GDELT news | Nothing qualified; lost before costs too |
| 100 (done) | Straddles on attention shocks (187) | Round 12's hedged short straddles | 2016-20 / 2021-26 | Round 96's page views | Nothing qualified; 13.0% before costs, 3.8% after |
| 101 (done) | Business-group spillovers (188) | Round 10's long-short stock futures, 5 a side | 2016-20 / 2021-26 | Round 10's cache, a list of 20 groups | Nothing qualified; t 0.18 |
| 102 (done) | Stock implied-volatility slope (189) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 9's F&O files | Data check failed; far-month options rarely trade |
| 103 (done) | High dividend yield (190) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Yahoo dividends and closes | None; high yield lost in the fit |
| 104 (done) | Shares linked in the news (191) | Round 10's long-short stock futures | 2016-20 / 2021-26 | GDELT co-mentions via BigQuery | None; lost in the fit |
| 105 (done) | Straddles sold overnight (192) | Nifty and Bank Nifty options, close to open | 2016-20 / 2021-26 | Round 9's F&O files | None; gross 3% a year, costs 12% to 13% |
| 106 (done) | Straddles sold over weekends (193), chosen after round 105 | Nifty and Bank Nifty options, close to open | 2016-20 / 2021-26 | Round 105's cache | None; no premium before costs |
| 107 (done) | Volatility of volatility (194) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 9's F&O files | None; too weak |
| 108 (done) | Dividend growth (195) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 103's Yahoo files | None; too weak |
| 109 (done) | Stock strangles sold (196) | Round 12's delta-hedged short options | 2016-20 / 2021-26 | Round 12's option cache | None; gross 11-13% a year, net t about 1 |
| 110 (done) | Credit-rating news (197) | Round 10's long-short stock futures | 2016-20 / 2021-26 | GDELT rating news via BigQuery | None; 12.4% a year but t 1.00 |
| 111 (done) | Regulator and investigator news (198) | Round 10's long-short stock futures | 2016-20 / 2021-26 | GDELT news via BigQuery | None |
| 112 (done) | Speculative call buying (199) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 10's cache | Qualified in the fit; test −3.0% a year, p 0.73 |
| 113 (done) | Implied volatility against its own year (200) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 107's cache | Data check failed; too little history in 2016-17 |
| 114 (done) | Straddles sold at expiry-day open (201), chosen after rounds 51 and 105 | Nifty and Bank Nifty options, open to settlement | 2016-20 / 2021-26 | Round 105's cache | None; t 1.19 and 1.02 once settled against the index |
| 115 (done) | Expiry-day straddles, both indexes (202), chosen after round 114 | Nifty and Bank Nifty options, open to settlement | 2016-20 / 2021-26 | Round 105's cache | None; a first run's pass came from a settlement error (corrected: t 1.15) |
| 116 (done) | Physical momentum (203), from arXiv | Round 10's long-short stock futures | 2016-20 / 2021-26 | Rounds 10 and 19's caches | None; too weak |
| 117 (done) | News network degree (204), from arXiv | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 104's GDELT pairs | None; lost in the fit |
| 118 (done) | Fading joint news coverage (205), chosen after round 117 | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 104's GDELT pairs | None |
| 119 (done) | Strangles in the last three days (206) | Nifty and Bank Nifty options, held to settlement | 2016-20 / 2021-26 | Round 105's cache, round 5's index closes | Qualified; test 6.4% a year, 6 of 6 years up, p 0.0023, fails the bar |
| 120 (done) | Promoter buying, buybacks, promoter selling or pledging (207-209) | Round 83's event book on stock futures | 2016-20 / 2021-26 | GDELT news addresses via BigQuery | None |
| 121 (done) | Buying after a fall of 20% in a month (210) | Round 83's event book on stock futures | 2016-20 / 2021-26 | Round 10's cache | None |
| 122 (done) | FIIs' and clients' index option positions (211-212) | Nifty near future, long or short | 2016-20 / 2021-26 | Participant OI files | None |
| 123 (done) | Selling straddles whose buyers kept losing (213) | Round 12's short hedged straddles | 2017-20 / 2021-26 | Round 12's option cache | None |
| 124 (done) | Cash-and-carry on the dearest stock futures (214) | Long shares, short their futures, to expiry | 2016-20 / 2021-26 | Round 10's cache, share files, Yahoo dividends | None |
| 125 (done) | Dearest futures' carry, shares kept and futures rolled (215) | Long shares, short futures, rolled monthly | 2016-20 / 2021-26 | As round 124 | None |
| 126 (done) | Peripheral against central stocks (216) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 10's cache | Data check failed |
| 127 (done) | Order and contract wins in the news (217) | Round 120's event book on stock futures | 2016-20 / 2021-26 | GDELT news addresses via BigQuery | None |
| 128 (done) | Brokers' upgrades against downgrades (218) | Long-short stock futures on news | 2016-20 / 2021-26 | GDELT news addresses via BigQuery | Data check failed |
| 129 (done) | Buying after brokers' upgrades (219) | Round 120's event book on stock futures | 2016-20 / 2021-26 | Round 128's GDELT file | None |
| 130 (done) | Bonus issues and stock splits (220) | Long stock futures on news | 2016-20 / 2021-26 | GDELT news addresses via BigQuery | Data check failed |
| 131 (done) | Overnight tug of war (221) | Long-short stock futures | 2016-20 / 2021-26 | NSE share files (opens) | Did not qualify |
| 132 (done) | Average trade size rose (222) | Long-short stock futures | 2016-20 / 2021-26 | NSE share files (trades) | Did not qualify |
| 133 (done) | Trend factor (223) | Long-short stock futures | 2016-20 / 2021-26 | Round 8's share returns | Did not qualify |
| 134 (done) | Reversal among drifting shares (224) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's share returns | Data check failed |
| 135 (done) | Nifty ETFs bought at a discount (225) | ETF against Nifty futures | 2010-20 / 2021-26 | NSE share files | Data check failed |
| 136 (done) | Call against put open-interest growth (226) | Long-short stock futures | 2016-20 / 2021-26 | NSE F&O files (option open interest) | Tested: p 0.062, fails |
| 137 (done) | Selling new stock-futures entrants (227) | Short stock futures on entry | 2016-20 / 2021-26 | Round 10's cache, share-file ISINs | Data check failed |
| 138 (done) | Nifty after high tail risk (228) | Nifty futures, long or flat or short | 2010-20 / 2021-26 | Round 8's share returns | Did not qualify (t −3.3) |
| 139 (done) | Nifty after low tail risk (229), chosen from round 138's fit | Nifty futures, long or flat | 2010-20 / 2021-26 | Round 8's share returns | Tested: p 0.10, fails |
| 140 (done) | Option-active futures in the expiry week (230) | Long-short stock futures, 5 days a month | 2016-20 / 2021-26 | Round 10's cache, round 136's option open interest | Did not qualify (t −3.6) |
| 141 (done) | Option-quiet futures in the expiry week (231), chosen from round 140's fit | Long-short stock futures, 5 days a month | 2016-20 / 2021-26 | As round 140 | Did not qualify (t 1.96) |
| 142 (done) | Option-active futures in the week after expiry (232) | Long-short stock futures, 5 days a month | 2016-20 / 2021-26 | As round 140 | Did not qualify |
| 143 (done) | Option-quiet against option-active, all month (233), chosen from rounds 140 to 142's fits | Long-short stock futures | 2016-20 / 2021-26 | As round 142 | Tested: lost 1.8% a year, fails |
| 144 (done) | Tone of results news (234) | Long-short stock futures | 2016-20 / 2021-26 | GDELT news addresses via BigQuery | Did not qualify |
| 145 (done) | Drift after the results reaction (235) | Long-short stock futures | 2016-20 / 2021-26 | Round 144's results news, round 10's cache | Data check failed |
| 146 (done) | Peer momentum (236) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's share returns | Did not qualify |
| 147 (done) | Following proprietary desks (237) | Nifty futures, long or short | 2013-20 / 2021-26 | NSE participant open interest | Did not qualify |
| 148 (done) | Continuing overreaction (238) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns, round 132's trading | Did not qualify |
| 149 (done) | Closes below the day's midpoint (239) | Long-short stock futures | 2016-20 / 2021-26 | NSE share files' high, low and close | Did not qualify |
| 150 (done) | Sensitivity to India VIX (240) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns, round 5's Nifty and VIX | Did not qualify |
| 151 (done) | Salience theory (241) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns | Did not qualify |
| 152 (done) | Timing the Nifty with return dispersion (242) | Nifty futures, long or flat/short | 2010-20 / 2021-26 | Round 8's share panel | Did not qualify |
| 153 (done) | Timing the Nifty with the 52-week and record highs (243) | Nifty futures, long or flat/short | 2010-20 / 2021-26 | Round 5's Sensex | Did not qualify |
| 154 (done) | The busy month a year ago (244) | Long-short stock futures | 2016-20 / 2021-26 | Round 132's rupees traded | Did not qualify |
| 155 (done) | Liquidity risk (245) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns, round 132's trading | Did not qualify |
| 156 (done) | Shares that hold up when liquidity dries up (246) | Long-short stock futures | 2016-20 / 2021-26 | As round 155 | Failed the test |
| 157 (done) | Late-day price pressure (247) | Long-short stock futures | 2016-20 / 2021-26 | NSE share files' last price and close | Did not qualify |
| 158 (done) | The trend in trading activity (248) | Long-short stock futures | 2016-20 / 2021-26 | Round 132's number of trades | Did not qualify |
| 159 (done) | Slow reaction to the rupee (249) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns, round 6's dollar-rupee | Did not qualify |
| 160 (done) | Continuing overreaction in the 200 most traded shares (250) | Shares against a Nifty short | 2010-20 / 2021-26 | Round 8's share panel | Did not qualify |
| 161 (done) | Drift after the biggest trading day (251) | Shares against a Nifty short | 2010-20 / 2021-26 | Round 8's share panel | Did not qualify |
| 162 (done) | Buying the biggest falls on heavy trading (252) | Shares against a Nifty short | 2010-20 / 2021-26 | As round 161 | Did not qualify |
| 163 (done) | Selling stock futures after a day of very heavy trading (253) | Stock futures short, Nifty long | 2016-20 / 2021-26 | Round 132's rupees traded | Did not qualify |
| 164 (done) | Buying shares with no day of heavy trading (254) | Shares against a Nifty short | 2010-20 / 2021-26 | Round 8's share panel | Did not qualify |
| 165 (done) | Timing the Nifty with policy uncertainty in the news (255) | Nifty futures, long or flat/short | 2017-20 / 2021-26 | GDELT EPU themes for India | Did not qualify |
| 166 (done) | Selling stock futures after a jump on heavy trading (256) | Stock futures short, Nifty long | 2016-20 / 2021-26 | As round 161, on stock futures | Failed the test |
| 167 (done) | Closes above the day's midpoint, ranked against beta (257) | Long-short stock futures | 2016-20 / 2021-26 | As round 149, with betas | Did not qualify |
| 168 (done) | Return kurtosis (258) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns | Did not qualify |
| 169 (done) | The call-put information ratio (259) | Long-short stock futures | 2016-20 / 2021-26 | Round 10's option open interest and prices | Did not qualify |
| 170 (done) | Four weak fit-year signals combined (260) | Long-short stock futures | 2016-20 / 2021-26 | Rounds 146, 148, 158 and 169 | Did not qualify |
| 171 (done) | The four weak signals combined, ranked against beta (261) | Long-short stock futures | 2016-20 / 2021-26 | As round 170, with betas | Did not qualify |
| 172 (done) | Momentum ranked against beta (262) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns, round 5's Nifty | Did not qualify |
| 173 (done) | Momentum in a book with equal betas on both sides (263) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns, round 10's futures | Did not qualify |
| 174 (done) | Reversal within return-based industries (264) | Long-short stock futures | 2016-20 / 2021-26 | Round 133's returns | Did not qualify |
| 175 (done) | Timing the Nifty with the market's delivery share (265) | Nifty futures, long or flat/short | 2010-20 / 2021-26 | Round 8's delivery files | Did not qualify |
| 176 (done) | Timing the Nifty with market turnover (266) | Nifty futures, long or flat/short | 2010-20 / 2021-26 | Round 8's share files | Did not qualify |
| 177 (done) | Timing the Nifty with average skewness (267) | Nifty futures, long or flat/short | 2010-20 / 2021-26 | Round 8's share panel | Did not qualify |
| 178 (done) | Timing the Nifty with average stock variance (268) | Nifty futures, long or flat/short | 2010-20 / 2021-26 | Round 8's share panel | Did not qualify |
| 179 (done) | Daytime reversal (269) | Long-short stock futures | 2016-20 / 2021-26 | NSE share files' open and close | Did not qualify |
| 180 (done) | Timing the Nifty with its overnight returns (270) | Nifty futures, long or flat/short | 2013-20 / 2021-26 | Round 5's Nifty opens | Did not qualify |
| 181 (done) | Following domestic institutions in index futures (271) | Nifty futures, long or short | 2013-20 / 2021-26 | NSE participant open interest | Failed the test |
| 182 (done) | Foreign investors' stock futures positions (272) | Nifty futures, long or short | 2013-20 | NSE participant open interest | No setting qualified |
| 183 (done) | Following foreign investors' daily flows (273) | Nifty futures, long or short | 2011-20 | NSDL daily FPI flows | No setting qualified |
| 184 (done) | Buying the tax year's biggest losers (274) | 200 most traded shares against Nifty, April only | 2010-20 | Round 8's NSE share files | No setting qualified |
| 185 (done) | Shares locked at their upper price limit (275) | Liquid NSE shares against Nifty | 2010-20 | NSE share files | Data check failed |
| 186 (done) | Locked upper closes, 5-purchase data check (276) | Liquid NSE shares against Nifty | 2010-20 | NSE share files | Lost in every fit year; no qualifier |
| 187 (done) | Buying after a locked lower close (277) | Liquid NSE shares against Nifty | 2010-20 | NSE share files | Data check failed |
| 188 (done) | A learned map from last month's daily returns (278) | Stock futures, long-short | 2016-20 | Round 8 shares, round 10 futures | No setting qualified |
| 189 (done) | Timing the Nifty with locked upper closes (279) | Nifty futures, long or flat or short | 2010-20 | NSE share files | No setting qualified |
| 190 (done) | Fading foreign investors' daily flows, held longer (280) | Nifty futures, long or short | 2011-20 | NSDL daily FPI flows | No setting qualified |
| 191 (done) | Fading only extreme weeks of foreign flows (281) | Nifty futures, long, flat or short | 2011-20 | NSDL daily FPI flows | No setting qualified |
| 192 (done) | Long-term winners in stock futures (282) | Stock futures, long-short | 2016-20 | Round 10 futures, round 134 shares | No setting qualified (t 1.93) |
| 193 (done) | Timing the Nifty with the US VIX (283) | Nifty futures, long or flat or short | 2010-20 | Yahoo VIX | No setting qualified |
| 194 (done) | Nominal price illusion in stock futures (284) | Stock futures, long-short | 2016-20 / 2021-26 | Round 10 futures | Failed the test |
| 195 (done) | The Supertrend rule on Nifty futures (285) | Nifty futures, long or flat or short | 2008-20 | Yahoo Nifty high, low and close | No setting qualified |
| 196 (done) | The 2-day RSI pullback rule on Nifty futures (286) | Nifty futures, long or flat | 2008-20 | Yahoo Nifty closes | No setting qualified |
| 197 (done) | Long-term winners against their industry (287) | Stock futures, long-short | 2016-20 | Round 10 futures, round 134 shares | No setting qualified |
| 198 (done) | Timing the Nifty with market breadth (288) | Nifty futures, long or flat or short | 2010-20 | NSE share files | Data check failed |
| 199 (done) | Market breadth, 5,000 share-day floor (289) | Nifty futures, long or flat or short | 2010-20 | NSE share files | No setting qualified |
| 200 (done) | The quarter's losers in the next quarter's first week (290) | 200 most traded shares against Nifty, 5 days a quarter | 2010-20 | Round 8's NSE share files | No setting qualified |
| 201 (done) | Month losers in stock futures, next month's first week (291) | Stock futures against Nifty, 5 days a month | 2016-20 | Round 10 futures, round 134 shares | No setting qualified |
| 202 (done) | Quarter losers held two weeks or a month (292) | 200 most traded shares against Nifty | 2010-20 | Round 8's NSE share files | No setting qualified |
| 203 (done) | Quarter losers among all liquid NSE shares (293) | Liquid NSE shares against Nifty, 5 days a quarter | 2010-20 | NSE share files | No setting qualified |
| 204 (done) | Timing the Nifty with FPI daily bond flows (294) | Nifty futures, long or flat or short | 2011-20 | NSDL daily FPI flows | No setting qualified |
| 205 (done) | Timing the Nifty with FPI primary-market buying (295) | Nifty futures, long or flat or short | 2012-20 | NSDL daily FPI flows | No setting qualified (t 1.80) |
| 206 (done) | Timing the Nifty with the number of new listings (296) | Nifty futures, long or flat or short | 2015-20 | NSE share files | No setting qualified |
| 207 (done) | Timing the Nifty with the rupee's last month (297) | Nifty futures, long or flat or short | 2012-20 | NSDL pages (RBI rate) | No setting qualified |
| 208 (done) | Timing the Nifty with implied correlation (298) | Nifty futures, long or short | 2017-20 | NSE F&O files | Data check failed |
| 209 (done) | Implied correlation, carried over days with no file (299) | Nifty futures, long or short | 2017-20 | NSE F&O files | No setting qualified |
| 210 (done) | Selling stock futures after equity-raising news (300) | Round 10's stock futures, short | 2016-20 / 2021-26 | GDELT news via BigQuery | Qualified, failed the test |
| 211 (done) | Timing the Nifty with the tone of all results news (301) | Nifty futures, long or short | 2017-20 / 2021-26 | GDELT news via BigQuery | Qualified, failed the test |
| 212 (done) | India against emerging markets, as a sign for the Nifty (302) | Nifty futures, long or flat or short | 2009-20 | Yahoo (EEM, rupee) | No setting qualified |
| 213 (done) | India against emerging markets, turned round (303) | Nifty futures, long or flat or short | 2009-20 | Yahoo (EEM, rupee) | No setting qualified |
| 214 (done) | Timing the Nifty with the US yield curve (304) | Nifty futures, long or flat or short | 2010-20 | Yahoo (^TNX, ^IRX) | No setting qualified |
| 215 (done) | Timing the Nifty with the copper-to-gold ratio (305) | Nifty futures, long or flat or short | 2009-20 | Yahoo (HG=F, GC=F) | No setting qualified |
| 216 (done) | Timing the Nifty with US credit (306) | Nifty futures, long or flat or short | 2009-20 | Yahoo (HYG, IEF) | No setting qualified |
| 217 (done) | Selling stock futures after news of a top officer or director leaving (307) | Round 10's stock futures, short | 2016-20 | GDELT news via BigQuery | No setting qualified |
| 218 (done) | Selling stock futures after news of capacity expansion (308) | Round 10's stock futures, short | 2016-20 | GDELT news via BigQuery | No setting qualified |
| 219 (done) | The skew premium in Nifty options (309) | Nifty options, put sold and call bought | 2009-20 | NSE option files | No setting qualified |
| 220 (done) | Selling the front of the Nifty volatility curve (310) | Nifty options, calendar spread | 2009-20 | NSE option files | Data check failed |
| 221 (done) | The Nifty calendar spread, each leg at its own strike (311) | Nifty options, calendar spread | 2009-20 | NSE option files | No setting qualified |
| 222 (done) | Prospect theory value in stock futures (312) | Round 10's long-short stock futures | 2016-20 | NSE futures and share files | No setting qualified |
| 223 (done) | The Nifty skew premium, three months at a time (313) | Nifty options, put sold and call bought | 2009-20 | NSE option files | No setting qualified |
| 224 (done) | The skew premium in Bank Nifty options (314) | Bank Nifty options, put sold and call bought | 2009-20 | NSE option files | No setting qualified |
| 225 (done) | Buying stock futures in the month their results are due (315) | Long stock futures against the market | 2017-20 | GDELT results news, round 10's caches | No setting qualified |
| 226 (done) | The Nifty and Bank Nifty skew premiums held together (316) | Nifty and Bank Nifty options, put sold and call bought | 2009-20 | NSE option files | No setting qualified |
| 227 (done) | Following foreign investors into sectors (317) | Round 6's sector indices against Nifty futures | 2012-20 | NSDL fortnightly sector pages | Data check failed |
| 228 (done) | Following foreign investors into sectors, 2016 to 2020 (318) | Round 6's sector indices against Nifty futures | 2016-20 | NSDL fortnightly sector pages | No setting qualified |
| 229 (done) | Three fit-year near misses held together (319) | Nifty futures and Nifty and Bank Nifty options | 2009-20 / 2021-26 | Rounds 212, 219 and 224's data | Qualified, failed the test |
| 230 (done) | Timing the Nifty with foreign investors' bond buying (320) | Nifty futures, long or flat or short | 2012-20 | NSDL daily FPI pages | No setting qualified |
| 231 (done) | Wikipedia views of Indian companies before Nifty moves (321) | Nifty futures, long or short each week | 2016-20 | Round 96's Wikipedia page views | No setting qualified |
| 232 (done) | The Nifty in results season (322) | Nifty futures, long or flat or short | 2009-20 | Round 5's Nifty | No setting qualified |
| 233 (done) | Wikipedia views of the Indian market's own pages (323) | Nifty futures, long or short each week | 2015-20 | BigQuery Wikipedia page views | Not run: data too dear |
| 234 (done) | Indian metal shares after copper moves (324) | Nifty Metal against Nifty futures | 2009-20 | Yahoo copper, round 6's sector index | No setting qualified |
| 235 (done) | The Nifty Next 50 against the Nifty after foreign selling (325) | Nifty Next 50 against Nifty futures | 2012-20 | NSDL daily FPI pages, round 6's index | No setting qualified |
| 236 (done) | Midcaps against the Nifty after fear (326) | Nifty Midcap 50 against Nifty futures | 2010-20 | Round 5's India VIX, round 6's index | No setting qualified |
| 237 (done) | Indian IT shares after Nasdaq moves (327) | Nifty IT against Nifty futures | 2009-20 | Yahoo Nasdaq, round 6's sector index | No setting qualified |
| 238 (done) | Indian pharma shares after the rupee weakens (328) | Nifty Pharma against Nifty futures | 2009-20 | Round 6's dollar-rupee and sector index | No setting qualified |
| 239 (done) | Indian auto shares after oil falls (329) | Nifty Auto against Nifty futures | 2009-20 | Yahoo Brent, round 6's sector index | No setting qualified |
| 240 (done) | FMCG shares against the Nifty after fear (330) | Nifty FMCG against Nifty futures | 2010-20 | Round 5's India VIX, round 6's index | No setting qualified |
| 241 (done) | Buying stock futures after news of a dividend increase (331) | Long stock futures on news | 2016-20 | GDELT news via BigQuery | Data check failed |
| 242 (done) | Dividend increase news, held for six months or a year (332) | Long stock futures on news | 2015-20 | GDELT news via BigQuery | No setting qualified |
| 243 (done) | Selling stock futures after news of an acquisition (333) | Short stock futures on news | 2015-20 | GDELT news via BigQuery | No setting qualified |
| 244 (done) | Buying stock futures after news of a demerger (334) | Long stock futures on news | 2015-20 | GDELT news via BigQuery | No setting qualified |
| 245 (done) | Selling stock futures after news of a default or insolvency (335) | Short stock futures on news | 2015-20 | GDELT news via BigQuery | No setting qualified |
| 246 (done) | Buying stock futures after news of a stock split or bonus issue (336) | Long stock futures on news | 2015-20 | GDELT news via BigQuery | No setting qualified |
| 247 (done) | Selling index straddles across RBI policy days (337) | Round 105's hedged straddle, one day per announcement | 2016-20 | Round 105's options, round 34's dates | No setting qualified |
| 248 (done) | Selling stock straddles only outside results months (338) | Round 12's hedged stock straddles | 2017-20 | Round 12's options, round 225's results days | No setting qualified |
| 249 (done) | Selling index straddles across US Federal Reserve announcements (339) | Round 247's hedged straddle, one night per announcement | 2016-20 | Round 105's options, the Fed's pages | No setting qualified |

### Round 31: near the 52-week high (George and Hwang, 2004)

- **Why:** US shares trading close to their 52-week high keep rising, because traders anchor to that high and under-react to good news. It is a slow, monthly signal, so costs are low, and no round has used it.
- **Score:** each share's price over its highest price in the last 250 share-file days, built from round 8's daily returns, which allow for splits (a cumulative product), so a split does not create a false high. Needs 200 of the 250 days, on round 8's calendar, as round 26's amendment did.
- **Book:** buy the N closest to their high, sell the N furthest, N = 10 or 20. 2 grid points.
- **Code to copy:** `r30.py` (round 8 history on round 10's machine) with the score swapped.

### Round 32: the slope of option volatility across expiries (Vasquez, 2017)

- **Why:** US delta-hedged straddles earn more when the next month's implied volatility is above this month's, and less when the curve is inverted. Round 12 found the option premium real before costs and too small after; sorting by slope may pick the straddles where the premium is larger.
- **Score:** each stock's at-the-money implied volatility on the next expiry less the near expiry, on the entry day.
- **Book:** round 12's machine: sell the N straddles with the most inverted slope and buy the N with the steepest, delta-hedged daily. N = 10 or 20. 2 grid points.
- **Data check first:** that round 9's F&O files give both expiries' at-the-money options for at least 80 stocks on 90% of entry days.

### Round 33: before US Federal Reserve announcements (Lucca and Moench, 2015)

- **Why:** US shares rose in the 24 hours before Fed rate announcements, and the drift has been reported in other markets. The Fed announces after the Indian close, so the Indian day of the announcement is the window.
- **Rule:** hold the Nifty future from the close the day before an announcement to the close on the announcement day. About 8 events a year.
- **Data:** the Fed's meeting calendar from `www.federalreserve.gov`. Allowed on 18 December.

### Round 34: Reserve Bank of India policy days

- **Why:** the same drift may appear before the RBI's own policy announcements, which come during Indian trading hours, and Bank Nifty is the index most tied to rates.
- **Rule:** hold the Bank Nifty future from the close two days before to the close the day before an RBI policy announcement. About 6 to 8 events a year.
- **Data:** the RBI's policy dates from `www.rbi.org.in`.

### Round 35: shares added to the Nifty 50 (Shleifer, 1986)

- **Why:** index funds must buy a share between the day its addition is announced and the day it joins. The effect is known to have shrunk, so this round has low odds and is last.
- **Rule:** buy each added share at the close after the announcement and sell at the close before it joins, against a short Nifty future.
- **Data:** announcement and effective dates from `www.niftyindices.com` press releases; about 4 to 8 additions a year, so power is low.

## Ideas set aside, so they are not picked again by mistake

- Futures trading above their share price (basis): too close to round 10's calendar spread (idea 61).
- The day before a market holiday: round 5, idea 23.
- Industry or sector momentum: round 6, idea 34.
- Short-selling files from NSE: nearly empty; the 2019 files say "No records".
- Any rule tuned again on rounds 9 or 29's test years: those years are used up for those ideas.

## CI

The repo went public on 18 December 2026, so GitHub's standard runners, macOS included, are free and every push is checked again. Before that, the private repo used up the account's 3,000 included minutes (7 jobs a push, one on macOS at 10 times the Linux rate).

## References

- George, T. J. and Hwang, C.-Y. (2004). The 52-week high and momentum investing. *Journal of Finance* 59(5), 2145-2176.
- Lucca, D. O. and Moench, E. (2015). The pre-FOMC announcement drift. *Journal of Finance* 70(1), 329-371.
- Shleifer, A. (1986). Do demand curves for stocks slope down? *Journal of Finance* 41(3), 579-590.
- Vasquez, A. (2017). Equity volatility term structures and the cross-section of option returns. *Journal of Financial and Quantitative Analysis* 52(6), 2727-2754.
