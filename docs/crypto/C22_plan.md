# Crypto round C22 plan: on-chain value (active addresses per dollar of market value) across ERC-20 perpetuals

Written and committed before any return of this idea was computed and before any on-chain data was fetched. The only
things looked at so far are the names of the Binance perpetuals on disk and the column layout of the public Ethereum
tables. Same method as C1 to C21 ([`METHOD.md`](METHOD.md)), with C14's perpetual-futures costs, funding accounting and
weekly timing, except where this plan says otherwise.

## Where the idea comes from

Crypto idea 37, from fresh research on 25 December 2026 and the cited paper (rule 3): Cong, Karolyi, Tang and Zhao,
"Crypto Value, Factor Pricing, and Market Segmentation", Management Science (2025). They build a crypto value measure
from on-chain activity against market value: a token used by many addresses for its size is cheap, one used by few is
dear, and a long-short sort on it earns a premium across tokens. The mechanism: network use is the fundamental that
token demand rests on, and prices drift back towards it when speculative attention fades.

Closest rounds: C5 (Wikipedia attention on Bitcoin alone), C10 (7-day reversal across spot coins), C6 to C8 (momentum
and low volatility), C14 (funding factor). None uses on-chain data across tokens. Value is low after a price rise, so
it may be a disguised reversal or long-term reversal signal; the overlap check below decides that before the fit.
Nothing in 2023 to 2026 shaped this specification; the paper's sort (thirds, equal weight, weekly) is copied without
tuning, and the round numbers below (13 weeks, 3 times, 200 addresses) were set without looking at any return.

## Data

- **Perpetuals:** Binance USDT-margined perpetuals already on disk (`data/crypto/binance_um/daily.npz`, `funding.npz`),
  read with C12's `perp_panel` and `funding_arrays`, as C14.
- **On-chain (exception to the brief, allowed for this round):** Google BigQuery's public tables
  `bigquery-public-data.crypto_ethereum.token_transfers` and `.tokens`, through the BigQuery connector (project
  tickforge), dry-run first, $8 budget for this round. Aggregates are built inside BigQuery and only small results are
  pulled; they are cached under `data/crypto/onchain_c22/` (outside git). Bytes and dollars are logged in the shared
  cost log.

## Mapping perpetuals to contracts (point in time)

1. **Base symbol:** the perpetual's name without `USDT`, and without a leading `1000000`, `1M` or `1000`; that prefix
   sets a multiplier (10^6 or 10^3) so the price per token is the close divided by it. If two perpetuals share a base,
   the one with the larger 30-day median quote volume at week t is used.
2. **Not candidates:** stablecoins, fiat and leveraged tokens (C6's `excluded`), pegged contracts (C12's rule); share,
   fund, index, commodity and currency perpetuals; coins whose own ledger is not Ethereum (layer-1 coins and tokens
   issued on another chain, whose ERC-20 versions are bridges). That list is fixed in an amendment after the mapping
   query (which shows which bases have an Ethereum contract at all) and before any return is computed.
3. **Candidate contracts:** rows of the `tokens` table whose upper-cased, trimmed `symbol` equals the base, whose
   `name` does not mark a wrapped, bridged or pegged copy (contains, in any case, `wrapped`, `bridged`, `peg`,
   `wormhole`, `(pos)`, `portal`, `binance`, `heco`, `bsc`, `allbridge`, `multichain`, `anyswap`, `celer`), and whose
   `decimals` is readable.
4. **The contract at week t:** for each base, the candidate with the most activity over the 13 weeks ending with week t
   (activity: the sum of its weekly active addresses, defined below). It is used only if that sum is at least 2,600
   (200 a week on average) **and** at least 3 times the second candidate's; otherwise the base is ambiguous or not an
   Ethereum token that week and is left out. This uses only weeks up to t, and follows a token that moves to a new
   contract under the same symbol.

## The signal (crypto idea 37)

Weeks run Monday 00:00 UTC to Sunday 24:00 UTC. At Sunday t's close (00:00 UTC Monday), using data up to then only:

- **Active addresses A(t):** distinct addresses that sent or received the mapped contract's token in week t (the zero
  address left out).
- **Supply proxy S(t):** cumulative net mint of the mapped contract up to the end of week t: every amount transferred
  from the zero address less every amount transferred to it, from the contract's first transfer on, divided by
  10^decimals.
- **Market value proxy M(t):** S(t) times the perpetual's Sunday close divided by its multiplier.
- **Value V(t) = A(t) / M(t).** A token is ranked only if A(t) > 0 and S(t) > 0.

Flaws of the supply proxy, stated now: tokens whose supply was assigned without a `Transfer` from the zero address,
or minted through a separate event, show little or negative supply (non-positive ones drop out; partly captured ones
look too cheap); burns sent to dead addresses other than zero are not subtracted; locked team, treasury and vesting
tokens count as circulating; tokens bridged away to other chains still count; rebasing tokens are mismeasured. Active
addresses include contracts, exchanges and bots, and airdrops inflate them.

## The book

- **Universe at Sunday t:** perpetuals eligible under C14's rule 1 (at least 90 days of candles, a close at t, not
  excluded, not pegged, at least 14 funding settlements in the last 7 days) whose base has a mapped contract and a
  ranked V(t). No volume cut.
- **Weights:** rank V(t); with n ranked tokens, k = floor(n / 3); long the k highest at +1/k each, short the k lowest at
  −1/k each (dollar neutral, gross 2). Fewer than 9 ranked tokens: no book (cash) that week. Ties by symbol order.
- **Timing (rule 1):** the book read at Sunday t's close is traded at Monday's close and held over days t + 2 to t + 8,
  as C14's weekly setting. A contract that stops trading earns nothing after its last close (C14's `legs`).
- **P&L and costs:** C14's `daily`: longs gain the move and pay funding, shorts the reverse; 0.07% a side on every
  change in weight. One setting only; no grid.

## Checks before the fit

1. **Data check:** at least 20 mapped, ranked tokens on average over the fit Sundays. If it fails, the idea is
   recorded and counted, and nothing is fitted.
2. **Overlap check (playbook, [`../IDEA_METHODS.md`](../IDEA_METHODS.md) section 3):** on the fit Sundays, the mean
   cross-sectional Spearman correlation of V(t) with C10's reversal score (minus the 7-day return) and, separately, with
   minus the 52-week (364-day) return, over the same universe. The 52-week return exists only from January 2021 (the
   panel starts in January 2020), so that one uses the fit Sundays from then. If either mean, in absolute value, is
   above 0.5, the idea is recorded as a variant of a tested one, counted, and not fitted.

## Fit, test and the bar

Fit 1 June 2020 to 31 December 2022; qualify with a Newey-West t of at least 2 after costs and more than half the
calendar years (2020, 2021, 2022) up. One test, only if it qualifies: 1 January 2023 to 30 November 2026. C19 to C22
run in parallel, so this is crypto idea 37 and the bar is **0.05 / 37 = 0.00135**, with the 6-month block bootstrap
and the 1.5-times-costs check (rule 4). Before anything is called a pass it is also checked for look-ahead, fills a
real order could not get, plain market exposure and doubled costs.

## Amendment 1 (after the mapping query, before any return was computed)

Written after the BigQuery tables were built (candidate contracts, weekly activity and mint/burn per contract, and the
week-by-week mapping) and after looking only at which bases got a mapped contract and over which months; no price,
return or value ranking of this idea had been computed.

1. **Excluded bases, as rule 2 above promised.** Shares, funds, indices, commodities, currencies and pre-listing share
   contracts (these perpetuals' ERC-20 matches are unrelated tokens), plus one more pre-listing private-company share
   perpetual first traded on 2 June 2026, which this record describes rather than names:

AAOI AAPL ABBV ACN ADBE AGPU AKAM ALAB AMAT AMC AMD AMDL AMGN AMZN ANET APLD APP ARM ASML ASTS AVGO AXTI BABA
BAC BE BITO BMNR BRKB BX BYD BZ CBRS CCJ CEG CHIP CIEN CL COHR COIN COPPER COST CRCL CRDO CRM CRML CRWD CRWV CSCO
CSOPSAMSUNG2L CSOPSKHYNIX2L CVNA CXMT DDOG DELL DIS DJT DKNG DRAM EBAY EIDO EQT ETN EWJ EWY EWZ EWZS FLNC FRHC GDX GEV
GLW GME GOOGL GPRO GS GTLB HANMI HD HIMS HK0625 HK0700 HK0992 HK1810 HK1888 HOOD HPE HUT HYUNDAI IBIT IBKR IBM IGV INTC
IONQ IREN IWM JNJ JPM KLAC KO KODEX200 KORU KUAISHOU LGELECTRONICS LITE LLY LRCX MARA MCD MDB MEITUAN MELI META MINIMAX
MP MRK MRNA MRVL MSFT MSTR MSTU MU NATGAS NAVER NBIS NET NFLX NIO NKE NOK NOW NVDA NVDL NVO OKLO ONDS OPENAI ORCL OXY
PANW PATH PAXG PAYP PDD PFE PLTR POPMART PYPL QCOM QQQ RDDT RDW RIVN RKLB SAMSUNG SAMSUNGEM SHOP SKDD SKHY SKHYNIX SKUU
SLX SMCI SMH SMR SNDK SNOW SNPS SNXX SOFI SONY SOXL SOXS SOXX SPCX SPY SQQQ STXX TBT TEAM TEM TENCENT TER TMF TQQQ TSLA
TSLL TSM TTWO TXN TZA UBER UNH UNITREE URNM USAR USDBRL UVXY V VKTX VRT WDC WMT XAG XAU XAUT XBI XIAOMI XLE XOM XPD XPT
ZHIPU ZHONGJI ZM ZS

   Coins whose own ledger is not Ethereum (layer-1 coins, and tokens issued mainly on another chain such as Solana,
   BNB Chain, Base, Arbitrum, Optimism, TON, Sui, Tron or a Cosmos chain), judged from what each project is, not from
   any price or on-chain number:

A ACE ACT AERGO AERO AI16Z AIXBT ALCH ALGO ALPACA AMB APT AR ARB ARC ARK ASTER ASTR ATOM AVAX AXL B3 BABY BABYDOGE BAKE
BAND BANK BAS BB BCH BNB BNC BOME BONK BRETT BSV BSW BTC BTS BTT BTTC C98 CAKE CAT CATI CC CELO CETUS CFX CGPT CHEEMS
CHESS CHILLGUY CKB CLANKER COCOS COS COTI CTK DASH DEEP DEGEN DGB DOGE DOGS DOT DRIFT DYM EGLD EOS ETC ETH EWT FARTCOIN
FIDA FIL FLOCK FLOW FLUX FORM FTM G GAS GLMR GMT GMX GOAT GRASS GRIFFAIN HAEDAL HBAR HIPPO HIVE HMSTR HNT ICP ICX INJ IO
IOST IOTA IOTX JOE JST JTO JUP KAIA KAS KAVA KDA KLAY KMNO KSM LAYER LINEA LISTA LIT LSK LTC LUNA LUNA2 LUNC MAGIC MANTA
ME MELANIA MERL MET MEW MINA MON MOODENG MOVR MUBARAK MYRO NEAR NEO NOT NTRN NULS OG ONE ONG ONT OP ORCA ORDI PENGU
PIPPIN PIXEL PLUME PNUT PONKE POPCAT PUMP PYTH QTUM QUICK RATS RAY RAYSOL REEF RENDER ROSE RUNE RVN S SAGA SATS SC SCRT
SEI SFP SLERF SLP SOL SOMI SRM STEEM STRK STX SUI SUN SWARMS TANSSI TAO THETA TIA TNSR TON TOSHI TRUMP TRX TST TWT USTC
VANA VANRY VELODROME VET VINE VIRTUAL W WAL WAVES WCT WEN WIF WLD XAI XEC XEM XLM XMR XRP XTZ XVG XVS ZEC ZEN ZEREBRO
ZETA ZIL ZK ZORA

   Every other base is left to the mechanical rules (activity, dominance and rule 2 below). A coin whose main token
   sat on its own chain for most of the panel's years is excluded (for example FTM, COTI); one whose main token was an
   ERC-20 through the fit years is kept on its Ethereum contract (for example CHZ, DYDX, SXP, DUSK).
2. **Contract older than the perpetual.** A mapped contract is used only if its first transfer is no later than the
   perpetual's first day on the panel (1 January 2020 for perpetuals that listed before the files start). Copies made
   after a listing to ride its name are thereby dropped. Contracts that launched on the listing day itself stay.
3. **How the mapping was built in BigQuery (as run):** candidates came from the `tokens` table on the upper-cased,
   trimmed symbol (128,800 contracts across 880 bases); the name filter and readable decimals were applied before the
   ranking; the 13-week activity sum counts each week's distinct addresses; ties are broken by address. A candidate
   with no transfers in a week counts zero for it. The dominance test compares with the second candidate after the
   name filter, including candidates that rule 2 later drops, so it can only be stricter.

## Reported beside (not judged)

Before costs; price and funding parts; long and short sides; average tokens ranked and held; beta to the Bitcoin
perpetual and the return beyond it; Indian tax: 30% of each positive month with no relief for losing months, and 1% TDS
on the notional of every sale (a long reduced or a short opened) treated as lost (the worst case; recovered at the
year's end it changes nothing). If a test is run: twice the costs and the two halves.

## Result (25 December 2026)

The data check passed (24.4 ranked tokens on average over the fit Sundays; 0 in the first weeks of June 2020, when few
mapped perpetuals had 90 days of candles, so 81% of fit Sundays had a book). The overlap check passed: the mean rank
correlation of value with minus the 7-day return was −0.03 and with minus the 52-week return −0.06. As expected from
the stated flaws, several older tokens (among them LINK, MKR, SNX, MANA, BAT, ZRX, LRC, OMG) never ranked, because their
supply was assigned without transfers from the zero address, so their supply proxy is zero or negative.

**Fit (June 2020 to December 2022): qualified.** 56.4% a year after costs (58.5% before), Newey-West t 2.36, 3 of 3
years up, Sharpe 0.96, beta to the Bitcoin perpetual −0.06; almost all from the long side (82% a year against −33% on
the short side), funding part 0.2% a year.

**Test (January 2023 to November 2026): failed rule 4.** 18.3% a year after costs, t 1.81, p 0.039 against the bar of
0.00135, block bootstrap p 0.033, 2 of 4 years up (2023 +46%, 2024 +32%, 2025 −0.4%, 2026 to November −8.5%); 17.1% at
1.5 times costs (p 0.049), 15.9% at twice costs. The first half of the test earned 35.5% a year (t 3.98), the second
1.9% (t 0.16): the premium faded after 2024. Beta to the Bitcoin perpetual 0.17, return beyond it 11.8% a year
(t 1.43). After 30% tax on positive months it is 4.2% a year; with 1% TDS on every sale treated as lost, 1.0% before
tax and −10% after it.
