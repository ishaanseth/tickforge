# Convenience targets. Every target is a thin wrapper over cmake / pip / pytest.
PY ?= python3
BUILD ?= build
DATE ?= 07302019
SYMBOLS ?= AAPL MSFT INTC CSCO

.PHONY: all build test cpptest pytest lint bench data data-study data-strategy figures real-figures studies forecast strategy scan round2 data-french round3 data-intl intl data-regions round4 data-funds fund data-india round5 data-india6 round6 data-nseopt round7 data-nsecm round8 data-nsefo round9 round10 round11 round12 round13 data-nseoi round14 round15 round16 round17 round18 round19 round20 round21 round22 round23 round24 round25 round26 round27 round28 round29 round30 round31 round32 data-fomc round33 data-rbi round34 data-niftyidx round35 data-nseban round36 round37 round38 round39 round40 round41 round42 round43 round44 round45 round46 round47 round48 round49 round50 round51 round52 round53 round54 round55 round56 round57 round58 round59 round60 round61 round62 round63 round64 round65 round66 round67 round68 round69 round70 round71 round72 round73 round74 round75 round76 round77 round78 round79 round80 round81 round82 round83 round84 round85 round86 round87 round88 round89 round90 round91 round92 round93 round94 round95 round96 round97 round98 round99 round100 round101 round102 round103 round104 round105 round106 round107 round108 round109 round110 round111 round112 round113 round114 round115 round116 round117 round118 round119 round120 round121 round122 round123 round124 round125 round126 round127 round128 round129 round130 round131 round132 round133 round134 round135 round136 round137 round138 round139 round140 round141 round142 round143 round144 round145 round146 round147 round148 round149 round150 round151 round152 round153 round154 round155 round156 round157 round158 round159 round160 round161 round162 round163 round164 round165 round166 round167 round168 round169 round170 round171 round172 round173 round174 round175 round176 round177 round178 round179 round180 round181 round182 round183 round184 round185 round186 round187 round188 round189 round190 round191 round192 round193 round194 round195 round196 round197 round198 round199 round200 round201 round202 round203 round204 round205 round206 round207 round208 round209 round210 round211 round212 round213 round214 round215 round216 round217 round218 round219 round220 round221 round222 round223 round224 round225 round226 round227 round228 round229 round230 round231 round232 round233 round234 round235 round236 round237 round238 round239 round240 round241 round242 round243 round244 round245 round246 round247 round248 round249 round250 round251 round252 round253 round254 round255 round256 round257 round258 round259 round260 round261 round262 round263 round264 round265 round266 round267 round268 round269 round270 round271 round272 round273 round274 round275 crypto paper notebooks clean

all: build test

build:            ## C++ library, tools, tests, benchmarks + editable Python package
	cmake -S . -B $(BUILD) -DCMAKE_BUILD_TYPE=Release
	cmake --build $(BUILD) -j
	$(PY) -m pip install --no-build-isolation -e . -q

cpptest: build
	ctest --test-dir $(BUILD) --output-on-failure -j

pytest:
	$(PY) -m pytest -q

test: cpptest pytest

lint:
	ruff check python tests scripts
	ruff format --check python tests scripts
	mypy

data:             ## one command: download Nasdaq ITCH 5.0 sample, verify md5, extract symbols
	$(PY) -m tickforge.data all --date $(DATE) --out data --symbols $(SYMBOLS)

data-study:       ## both study days (30 Jul fit, 30 Aug test; about 7.7 GB of downloads)
	$(PY) -m tickforge.data all --date 07302019 --out data --symbols $(SYMBOLS)
	$(PY) -m tickforge.data all --date 08302019 --out data --symbols $(SYMBOLS)

data-strategy: data-study  ## five more untouched days for the strategy test (about 23 GB of downloads)
	for d in 10302019 12302019 01302020 01302019 03272019; do \
	  $(PY) -m tickforge.data all --date $$d --out data --symbols $(SYMBOLS) || exit 1; done

bench: build      ## C++ micro-benchmarks + latency percentiles + Python comparisons -> results/
	$(PY) scripts/run_benchmarks.py --build $(BUILD) --out results

figures:          ## regenerate docs/figures and results/*.json from real runs
	$(PY) scripts/make_figures.py --out docs/figures --results results

real-figures:     ## the AAPL versions of the core figures (needs `make data`)
	$(PY) scripts/make_figures.py --source real --symbol AAPL --out docs/figures --results results/real

forecast:         ## out-of-sample mid-move forecasting benchmark (needs `make data-study`; --deep needs torch)
	$(PY) scripts/forecast_benchmark.py --out results/real/forecast.json

studies:          ## real-data microstructure studies -> results/real/studies.json, docs/figures/real_*.png
	$(PY) scripts/real_studies.py --out docs/figures --results results/real

strategy:         ## tune on 30 Jul, check on 30 Aug, then the frozen rules on 5 new days (needs `make data-strategy`)
	$(PY) scripts/strategy_search.py fit
	$(PY) scripts/strategy_search.py validate
	$(PY) scripts/strategy_search.py test
	$(PY) scripts/strategy_report.py

scan: build       ## round 2: stream all 21 days through tf_scan, 4 at a time, into data/scan (about 170 GB of downloads, none kept)
	for i in 1 2 3 4; do scripts/round2/scan_days.sh scripts/round2/days.txt & sleep 2; done; wait

round2:           ## round 2: tune every idea on the 2019-20 days, then run the frozen rules on the test days (needs `make scan`)
	cd scripts/round2 && for s in "close" "open"; do $(PY) auction.py fit $$s; done
	cd scripts/round2 && for m in leadlag flow latemom; do $(PY) $$m.py fit; done
	cd scripts/round2 && $(PY) auction.py test close && $(PY) latemom.py test && $(PY) report.py

data-french:      ## round 3: daily returns since 1926 from Kenneth French's data library -> data/french
	cd scripts/round3 && $(PY) download.py

round3:           ## round 3: tune five daily ideas on 1926-1999, then run the frozen rules once on 2000 onwards
	cd scripts/round3 && $(PY) ideas.py fit all && $(PY) freeze.py
	cd scripts/round3 && $(PY) ideas.py test all && $(PY) r3report.py

data-intl:        ## non-US test: Kenneth French's 21 country market files -> data/french/intl
	mkdir -p data/french/intl && curl -fsSL -o data/french/intl/F-F_International_Countries.zip https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_International_Countries.zip

intl:             ## run round 3's rule 13 once on the country markets -> results/intl/
	$(PY) scripts/round3/intl.py

data-regions:     ## round 4: daily regional factors for Europe, Japan, Asia Pacific and North America -> data/french/regions
	cd scripts/round3 && $(PY) r4common.py

round4:           ## round 4: tune four ideas on 1990-2006, then run the frozen rules once on 2007 onwards
	cd scripts/round3 && $(PY) r4ideas.py fit all && $(PY) r4freeze.py
	cd scripts/round3 && $(PY) r4ideas.py test all

data-funds:       ## fund test: daily IMTM and EFA prices from Yahoo Finance's chart service -> data/funds
	cd scripts/round3 && $(PY) fund.py download

fund:             ## run round 4's state-gated momentum once on long IMTM, short EFA -> results/fund/
	cd scripts/round3 && $(PY) fund.py

data-india:       ## round 5: daily Nifty, Nifty Bank, Sensex, India VIX and S&P 500 from Yahoo Finance -> data/india
	cd scripts/round3 && $(PY) r5common.py

round5:           ## round 5: tune fourteen ideas on Nifty futures 2007-2016, then run the frozen rules once on 2017 onwards
	cd scripts/round3 && $(PY) r5ideas.py fit all && $(PY) r5freeze.py
	cd scripts/round3 && $(PY) r5ideas.py test all

data-india6:      ## round 6: daily NSE sector indices, Nifty Midcap 50, Nifty Next 50 and dollar-rupee from Yahoo Finance -> data/india6
	cd scripts/round3 && $(PY) r6.py download

round6:           ## round 6: tune eight sector and size ideas on 2011-2018, then run the frozen rules once on 2019 onwards
	cd scripts/round3 && $(PY) r6.py fit && $(PY) r6.py freeze
	cd scripts/round3 && $(PY) r6.py test

data-nseopt:      ## round 7: NSE F&O bhavcopy files for each rule's entry days -> data/nseopt (needs round 5's data)
	cd scripts/round3 && $(PY) r7.py download

round7:           ## round 7: tune six option-selling ideas on 2009-2016 expiries, then run the frozen rules once on 2017 onwards
	cd scripts/round3 && $(PY) r7.py fit && $(PY) r7.py freeze
	cd scripts/round3 && $(PY) r7.py test

data-nsecm:       ## round 8: NSE's daily share price and delivery files, Oct 2007 to Dec 2026, and split events from Yahoo -> data/nsecm (needs round 5's data)
	cd scripts/round3 && $(PY) r8.py download && $(PY) r8.py splits

round8:           ## round 8: check the share data, tune six stock-picking ideas on 2009-2016, then run the frozen rules once on 2017 onwards
	cd scripts/round3 && $(PY) r8.py check && $(PY) r8.py fit && $(PY) r8.py freeze
	cd scripts/round3 && $(PY) r8.py test
	cd scripts/round3 && $(PY) r8report.py

data-nsefo:       ## round 9: NSE's daily F&O bhavcopy for every trading day, May 2016 to Dec 2026 -> data/nsefo (needs round 5's data; reuses round 7's files)
	cd scripts/round3 && $(PY) r9.py download

round9:           ## round 9: check the data and that round 7's rule is reproduced, then run the four frozen tests once
	cd scripts/round3 && $(PY) r9.py check && $(PY) r9.py test
	cd scripts/round3 && $(PY) r9report.py

round10:          ## round 10: read stock futures and options from round 9's files, check them, tune five ideas on 2016-2020 expiries, then run the frozen rules once on 2021 onwards (needs make data-nsefo and make data-nsecm)
	cd scripts/round3 && $(PY) r10.py parse && $(PY) r10.py check && $(PY) r10.py fit
	cd scripts/round3 && $(PY) r10.py test
	cd scripts/round3 && $(PY) r10report.py

round11:          ## round 11: round 10's build-up rule reversed and three reversal ideas in stock futures, tuned on 2016-2020 expiries, then run once on 2021 onwards (needs make round10's cache)
	cd scripts/round3 && $(PY) r11.py check && $(PY) r11.py fit
	cd scripts/round3 && $(PY) r11.py test
	cd scripts/round3 && $(PY) r11report.py

round12:          ## round 12: sell or buy delta-hedged straddles on NSE stock options, tuned on 2016-2020 expiries, then run once on 2021 onwards (needs make round10's cache)
	cd scripts/round3 && $(PY) r12.py parse && $(PY) r12.py check && $(PY) r12.py fit
	cd scripts/round3 && $(PY) r12.py test
	cd scripts/round3 && $(PY) r12report.py

round13:          ## round 13: round 12's short straddles re-hedged weekly or not at all, tuned on 2016-2020 expiries, then run once on 2021 onwards (needs make round12's cache)
	cd scripts/round3 && $(PY) r13.py fit
	cd scripts/round3 && $(PY) r13.py test
	cd scripts/round3 && $(PY) r13report.py

data-nseoi:       ## round 14: NSE's daily participant-wise open interest files, from nsearchives.nseindia.com (needs round 5's data)
	cd scripts/round3 && $(PY) r14.py download

round14:          ## round 14: trade the Nifty future weekly on who holds index futures, tuned to 2018, then run once on 2019 onwards (needs make data-nseoi)
	cd scripts/round3 && $(PY) r14.py check && $(PY) r14.py fit
	cd scripts/round3 && $(PY) r14.py test
	cd scripts/round3 && $(PY) r14report.py

round15:          ## round 15: betting against beta, lottery stocks and steady winners in NSE stock futures, tuned on 2016-2020 expiries, then run once on 2021 onwards (needs make round10's cache)
	cd scripts/round3 && $(PY) r15.py check && $(PY) r15.py fit
	cd scripts/round3 && $(PY) r15.py test
	cd scripts/round3 && $(PY) r15report.py

round16:          ## round 16: betting against beta with each side held at a beta of one, one fixed rule, fit years described, then run once on 2021 onwards (needs make round10's cache)
	cd scripts/round3 && $(PY) r16.py fit
	cd scripts/round3 && $(PY) r16.py test
	cd scripts/round3 && $(PY) r16report.py

round17:          ## round 17: same-calendar-month seasonality in NSE shares on round 8's machine, tuned on 2009-2016, then run once on 2017 onwards (needs make round8's data)
	cd scripts/round3 && $(PY) r17.py check && $(PY) r17.py fit
	cd scripts/round3 && $(PY) r17.py diag && $(PY) r17.py test
	cd scripts/round3 && $(PY) r17report.py

round18:          ## round 18: volume shocks in NSE shares on round 8's machine, tuned on 2009-2016, then run once on 2017 onwards (needs make round8's data)
	cd scripts/round3 && $(PY) r18.py check && $(PY) r18.py fit
	cd scripts/round3 && $(PY) r18.py test
	cd scripts/round3 && $(PY) r18report.py

round19:          ## round 19: round 18's volume ratio on round 10's long-short stock-futures book, tuned on 2016-2020 expiries, then run once on 2021 onwards (needs make round8 and round10's data)
	cd scripts/round3 && $(PY) r19.py check && $(PY) r19.py fit
	cd scripts/round3 && $(PY) r19.py test
	cd scripts/round3 && $(PY) r19report.py

round20:          ## round 20: sell the 20 most neglected stock futures against Nifty futures, one fixed rule, run once on 2021 onwards (needs make round19)
	cd scripts/round3 && $(PY) r20.py fit
	cd scripts/round3 && $(PY) r20.py test
	cd scripts/round3 && $(PY) r20report.py

round21:          ## round 21: the moon and Nifty futures, tuned on 2007-2016, then run once on 2017 onwards if anything qualifies (needs make data-india)
	cd scripts/round3 && $(PY) r21.py fit
	cd scripts/round3 && $(PY) r21.py test
	cd scripts/round3 && $(PY) r21report.py

round22:          ## round 22: the moon study's own rule (7 days each way), fixed after round 21 and run once on 2017 onwards (needs make round21)
	cd scripts/round3 && $(PY) r22.py freeze
	cd scripts/round3 && $(PY) r22.py test
	cd scripts/round3 && $(PY) r22report.py

round23:          ## round 23: frog-in-the-pan momentum on NSE shares, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies (needs make round8)
	cd scripts/round3 && $(PY) r23.py check && $(PY) r23.py fit
	cd scripts/round3 && $(PY) r23.py test
	cd scripts/round3 && $(PY) r23report.py

round24:          ## round 24: last month's 40 biggest winners among NSE shares, one fixed rule, run once on 2017 onwards (needs make round8)
	cd scripts/round3 && $(PY) r24.py fit
	cd scripts/round3 && $(PY) r24.py test && $(PY) r24.py baseline
	cd scripts/round3 && $(PY) r24report.py

round25:          ## round 25: shares that lagged their usual companions on round 10's long-short stock-futures book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies (needs round10's data)
	cd scripts/round3 && $(PY) r25.py check && $(PY) r25.py fit
	cd scripts/round3 && $(PY) r25.py gross && $(PY) r25.py test
	cd scripts/round3 && $(PY) r25report.py

round26:          ## round 26: rising against falling delivery share on round 10's long-short stock-futures book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies (needs make round8 and round10's data)
	cd scripts/round3 && $(PY) r26.py check && $(PY) r26.py fit
	cd scripts/round3 && $(PY) r26.py gross && $(PY) r26.py test
	cd scripts/round3 && $(PY) r26report.py

round27:          ## round 27: round 26's delivery rule at N = 20, fixed after its fit and run once on 2021 onwards (needs make round26)
	cd scripts/round3 && $(PY) r27.py freeze
	cd scripts/round3 && $(PY) r27.py test
	cd scripts/round3 && $(PY) r27report.py

round28:          ## round 28: shares' overnight moves on round 10's long-short stock-futures book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies (needs make round8 and round10's data)
	cd scripts/round3 && $(PY) r28.py check && $(PY) r28.py fit
	cd scripts/round3 && $(PY) r28.py gross && $(PY) r28.py test
	cd scripts/round3 && $(PY) r28report.py

round29:          ## round 29: stock futures rollover against its usual on round 10's long-short book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies (needs round10's data)
	cd scripts/round3 && $(PY) r29.py check && $(PY) r29.py fit
	cd scripts/round3 && $(PY) r29.py gross && $(PY) r29.py test
	cd scripts/round3 && $(PY) r29report.py

round30:          ## round 30: the least liquid stock futures against the most liquid on round 10's long-short book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies (needs make round8 and round10's data)
	cd scripts/round3 && $(PY) r30.py check && $(PY) r30.py fit
	cd scripts/round3 && $(PY) r30.py gross && $(PY) r30.py test
	cd scripts/round3 && $(PY) r30report.py

round31:          ## round 31: stock futures near their 52-week high against those far below it on round 10's long-short book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies (needs make round8 and round10's data)
	cd scripts/round3 && $(PY) r31.py check && $(PY) r31.py fit
	cd scripts/round3 && $(PY) r31.py gross && $(PY) r31.py test
	cd scripts/round3 && $(PY) r31report.py

round32:          ## round 32: sell hedged straddles where the option volatility curve is most inverted on round 12's machine, tuned on 2016-2020 expiries if the data check passes (needs make round12's data)
	cd scripts/round3 && $(PY) r32.py check && $(PY) r32.py fit
	cd scripts/round3 && $(PY) r32.py gross && $(PY) r32.py test
	cd scripts/round3 && $(PY) r32report.py

data-fomc:        ## the Fed's scheduled meeting pages, 1997-2026, from www.federalreserve.gov (needs that host allowed)
	cd scripts/round3 && $(PY) r33.py download

round33:          ## round 33: Nifty futures held into scheduled Fed announcements on round 5's machine, tuned on 2007-2016, then run once on 2017 onwards if anything qualifies (needs make data-india and data-fomc)
	cd scripts/round3 && $(PY) r33.py check && $(PY) r33.py fit
	cd scripts/round3 && $(PY) r33.py gross && $(PY) r33.py test
	cd scripts/round3 && $(PY) r33report.py

data-rbi:         ## the RBI's monetary policy listing, one page per financial year 2007-08 to 2026-27, from www.rbi.org.in (needs that host allowed)
	cd scripts/round3 && $(PY) r34.py download

round34:          ## round 34: Bank Nifty futures held into RBI policy announcements on round 5's machine, tuned on 2007-2016, then run once on 2017 onwards if anything qualifies (needs make data-india and data-rbi)
	cd scripts/round3 && $(PY) r34.py check && $(PY) r34.py fit
	cd scripts/round3 && $(PY) r34.py gross && $(PY) r34.py test
	cd scripts/round3 && $(PY) r34report.py

data-niftyidx:    ## NSE Indices' press release list and its index change notices, 2007 to 2026, from www.niftyindices.com (needs that host allowed)
	cd scripts/round3 && $(PY) r35.py download

round35:          ## round 35: shares added to the Nifty 50, bought after the announcement and sold at the funds' close against Nifty, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies (needs make data-nsecm, data-niftyidx and pdftotext)
	cd scripts/round3 && $(PY) r35.py check && $(PY) r35.py fit
	cd scripts/round3 && $(PY) r35.py gross && $(PY) r35.py test
	cd scripts/round3 && $(PY) r35report.py

data-nseban:      ## NSE's daily F&O ban lists, December 2008 to 16 December 2026, from nsearchives.nseindia.com (needs that host allowed)
	cd scripts/round3 && $(PY) r36.py download

round36:          ## round 36: shares entering NSE's F&O ban, bought at the close and held 5 or 10 days against Nifty, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies (needs make data-nsecm and data-nseban)
	cd scripts/round3 && $(PY) r36.py check && $(PY) r36.py fit
	cd scripts/round3 && $(PY) r36.py gross && $(PY) r36.py test
	cd scripts/round3 && $(PY) r36report.py

round37:          ## round 37: shares dropped from the Nifty 50, bought at the funds' selling close and held 10 or 20 days against Nifty, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies (needs make data-nsecm, data-niftyidx and pdftotext)
	cd scripts/round3 && $(PY) r37.py check && $(PY) r37.py fit
	cd scripts/round3 && $(PY) r37.py gross && $(PY) r37.py test
	cd scripts/round3 && $(PY) r37report.py

round38:          ## round 38: the 200 most traded shares with the worst return over months t-35 to t-12, bought against Nifty each month end, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies (needs make data-nsecm)
	cd scripts/round3 && $(PY) r38.py check && $(PY) r38.py fit
	cd scripts/round3 && $(PY) r38.py gross && $(PY) r38.py test
	cd scripts/round3 && $(PY) r38report.py

round39:          ## round 39: the 200 most traded shares with the best return over months t-35 to t-12, bought against Nifty each month end, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies (needs make data-nsecm)
	cd scripts/round3 && $(PY) r39.py check && $(PY) r39.py fit
	cd scripts/round3 && $(PY) r39.py gross && $(PY) r39.py test
	cd scripts/round3 && $(PY) r39report.py

round40:          ## round 40: shares bought after a split or bonus and held 60 or 120 days against Nifty, tuned on 2009-2016 if the data check passes (needs make data-nsecm)
	cd scripts/round3 && $(PY) r40.py check && $(PY) r40.py fit
	cd scripts/round3 && $(PY) r40report.py

round41:          ## round 41: stock futures dear against their share bought, cheap ones sold, each month, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r41.py check && $(PY) r41.py fit && $(PY) r41.py gross

round42: round41  ## round 42: round 41's score reversed, chosen after its fit, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r42.py fit
	cd scripts/round3 && $(PY) r41report.py

round43:          ## round 43: stock futures traded least against their share bought, most sold, each month, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r43.py parse && $(PY) r43.py check && $(PY) r43.py fit && $(PY) r43.py gross
	cd scripts/round3 && $(PY) r43report.py

round44:          ## round 44: round 42's cheap-against-dear futures with the gap taken at the trading close, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r44.py check && $(PY) r44.py fit && $(PY) r44.py gross
	cd scripts/round3 && $(PY) r44report.py

round45:          ## round 45: shares added to the Nifty Next 50, bought after the announcement and sold at the funds' close against Nifty, tuned on 2009-2016 (needs make data-nsecm data-niftyidx)
	cd scripts/round3 && $(PY) r45.py check && $(PY) r45.py fit && $(PY) r45.py gross
	cd scripts/round3 && $(PY) r45report.py

round46:          ## round 46: residual momentum bought each month against Nifty, tuned on 2009-2016 (needs make data-nsecm)
	cd scripts/round3 && $(PY) r46.py check && $(PY) r46.py fit && $(PY) r46.py gross
	cd scripts/round3 && $(PY) r46report.py

round47:          ## round 47: round 46's residual momentum on round 10's long-short stock futures book, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r47.py check && $(PY) r47.py fit && $(PY) r47.py gross
	cd scripts/round3 && $(PY) r47report.py

round48:          ## round 48: pairs trading in stock futures by the distance method, tuned on 2016-2020, then run once on 2021 onwards (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r48.py check && $(PY) r48.py fit && $(PY) r48.py gross && $(PY) r48.py test
	cd scripts/round3 && $(PY) r48report.py

round49:          ## round 49: residual reversal in stock futures, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r49.py check && $(PY) r49.py fit && $(PY) r49.py gross
	cd scripts/round3 && $(PY) r49report.py

round50:          ## round 50: four stock-futures signals combined by average rank, tuned on 2016-2020, then run once on 2021 onwards (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r50.py check && $(PY) r50.py fit && $(PY) r50.py gross && $(PY) r50.py test
	cd scripts/round3 && $(PY) r50report.py

round51:          ## round 51: one-day short straddles on weekly index options, tuned on expiries to 2020 (needs make data-nsefo)
	cd scripts/round3 && $(PY) r51.py check && $(PY) r51.py fit && $(PY) r51.py gross
	cd scripts/round3 && $(PY) r51report.py

round52:          ## round 52: twelve-month momentum on round 10's stock futures book, tuned on 2016-2020 (needs make data-nsefo)
	cd scripts/round3 && $(PY) r52.py check && $(PY) r52.py fit && $(PY) r52.py gross
	cd scripts/round3 && $(PY) r52report.py

round53:          ## round 53: rotation among five stock-futures signals, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r53.py check && $(PY) r53.py fit && $(PY) r53.py gross
	cd scripts/round3 && $(PY) r53report.py

round54:          ## round 54: futures of shares expected to pay a dividend that month, tuned on 2016-2020 (needs make data-nsefo; downloads Yahoo dividend dates)
	cd scripts/round3 && $(PY) r54.py download && $(PY) r54.py check && $(PY) r54.py fit && $(PY) r54.py gross
	cd scripts/round3 && $(PY) r54report.py

round55:          ## round 55: four stock-futures signals weighted by past regression slopes, tuned on 2016-2020 (needs make data-nsefo data-nsecm)
	cd scripts/round3 && $(PY) r55.py check && $(PY) r55.py fit && $(PY) r55.py gross
	cd scripts/round3 && $(PY) r55report.py

round56:          ## round 56: dual momentum among four NSE ETFs and gold, tuned on 2008-2016 (downloads Yahoo prices; needs make data-india data-india6)
	cd scripts/round3 && $(PY) r56.py download && $(PY) r56.py check && $(PY) r56.py fit && $(PY) r56.py gross
	cd scripts/round3 && $(PY) r56report.py

round57:          ## round 57: index futures toward max pain before each option expiry, tuned on 2016-2020 (needs make data-nsefo data-india)
	cd scripts/round3 && $(PY) r57.py read && $(PY) r57.py check && $(PY) r57.py fit && $(PY) r57.py gross
	cd scripts/round3 && $(PY) r57report.py

round58:          ## round 58: index futures away from max pain on the day before expiry, tested once (needs make round57)
	cd scripts/round3 && $(PY) r58.py test && $(PY) r58.py fit_years
	cd scripts/round3 && $(PY) r58report.py

round59:          ## round 59: stock futures toward or away from max pain before the monthly expiry, tuned on 2016-2020 (needs make data-nsefo)
	cd scripts/round3 && $(PY) r59.py read && $(PY) r59.py check && $(PY) r59.py fit && $(PY) r59.py gross
	cd scripts/round3 && $(PY) r59report.py

round60:          ## round 60: away from max pain with 5, 10 or 20 shares a side (needs make round59)
	cd scripts/round3 && $(PY) r60.py fit && $(PY) r60.py gross
	cd scripts/round3 && $(PY) r60report.py

round61:          ## round 61: the month's winning stock futures on the day before expiry (needs make data-nsefo)
	cd scripts/round3 && $(PY) r61.py fit && $(PY) r61.py gross
	cd scripts/round3 && $(PY) r61report.py

round62:          ## round 62: four weak edges in one book, fit on 2016-20 and tested once on 2021-26 (needs make round12 round56 round59 round61)
	cd scripts/round3 && $(PY) r62.py fit && $(PY) r62.py test
	cd scripts/round3 && $(PY) r62diag.py && $(PY) r62report.py

paper:            ## the paper records for rounds 62, 66 and 9: download the latest NSE, ETF and index files and update paper/
	cd scripts/round3 && $(PY) paper62.py daily && $(PY) paper66.py daily && $(PY) paper9.py daily

round63:          ## round 63: stocks ranked by the month's change in call and put implied volatility (nothing qualified, so no test) -> results/round63/
	cd scripts/round3 && $(PY) r63.py check && $(PY) r63.py fit && $(PY) r63.py gross
	cd scripts/round3 && $(PY) r63report.py

round64:          ## round 64: stock futures ranked by realised less implied volatility, tested once on 2021-26 (fails) -> results/round64/
	cd scripts/round3 && $(PY) r64.py check && $(PY) r64.py fit && $(PY) r64.py gross && $(PY) r64.py test
	cd scripts/round3 && $(PY) r64report.py

round65:          ## round 65: calm against erratic stock futures, tested once on 2021-26 (fails) -> results/round65/
	cd scripts/round3 && $(PY) r65.py check && $(PY) r65.py fit && $(PY) r65.py gross && $(PY) r65.py test
	cd scripts/round3 && $(PY) r65report.py

round66:          ## round 66: momentum, lottery and 52-week high on stock futures fitted on 2010-20, tested once on 2021-26 (all fail) -> results/round66/
	cd scripts/round3 && $(PY) longfo.py download && $(PY) longfo.py check
	cd scripts/round3 && $(PY) r66.py check && $(PY) r66.py fit && $(PY) r66.py gross && $(PY) r66.py test
	cd scripts/round3 && $(PY) r66report.py

round67:          ## round 67: put skew and futures carry on stock futures fitted on 2010-20 (nothing qualified, so no test) -> results/round67/
	cd scripts/round3 && $(PY) r67.py check && $(PY) r67.py fit && $(PY) r67.py gross
	cd scripts/round3 && $(PY) r67report.py

round68:          ## round 68: put-call ratio and frog in the pan on stock futures fitted on 2010-20 (nothing qualified, so no test) -> results/round68/
	cd scripts/round3 && $(PY) r68.py fit && $(PY) r68.py gross
	cd scripts/round3 && $(PY) r68report.py

round69:          ## round 69: same-month seasonality and long-term reversal on stock futures fitted on 2013-20 (nothing qualified, so no test) -> results/round69/
	cd scripts/round3 && $(PY) r69.py fit && $(PY) r69.py gross
	cd scripts/round3 && $(PY) r69report.py

round70:          ## round 70: futures volume shocks and open-interest growth fitted on 2010-20 (nothing qualified, so no test) -> results/round70/
	cd scripts/round3 && $(PY) r70.py fit && $(PY) r70.py gross
	cd scripts/round3 && $(PY) r70report.py

round71:          ## round 71: residual and intermediate momentum on stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round71/
	cd scripts/round3 && $(PY) r71.py fit && $(PY) r71.py gross
	cd scripts/round3 && $(PY) r71report.py

round72:          ## round 72: downside beta and coskewness on stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round72/
	cd scripts/round3 && $(PY) r72.py fit && $(PY) r72.py gross
	cd scripts/round3 && $(PY) r72report.py

round73:          ## round 73: basis momentum in stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round73/
	cd scripts/round3 && $(PY) r73.py fit && $(PY) r73.py gross
	cd scripts/round3 && $(PY) r73report.py

round74:          ## round 74: price acceleration and return skewness on stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round74/
	cd scripts/round3 && $(PY) r74.py fit && $(PY) r74.py gross
	cd scripts/round3 && $(PY) r74report.py

round75:          ## round 75: futures churn and news-day drift fitted on 2010-20 (nothing qualified, so no test) -> results/round75/
	cd scripts/round3 && $(PY) r75.py fit && $(PY) r75.py gross
	cd scripts/round3 && $(PY) r75report.py

round76:          ## round 76: dear against cheap stock futures, fitted on 2010-20, tested once on 2021-26 (fails) -> results/round76/
	cd scripts/round3 && $(PY) r76.py fit && $(PY) r76.py gross && $(PY) r76.py test
	cd scripts/round3 && $(PY) r76report.py

round77:          ## round 77: Nifty and Bank Nifty futures timed by put-call ratio, open-interest build-up and rollover, fitted on 2010-20 (nothing qualified) -> results/round77/
	cd scripts/round3 && $(PY) r77.py read && $(PY) r77.py check && $(PY) r77.py fit && $(PY) r77.py gross && $(PY) r77.py test
	cd scripts/round3 && $(PY) r77report.py

round78:          ## round 78: weekly and residual weekly reversal in stock futures, fitted on 2010-20 (nothing qualified) -> results/round78/
	cd scripts/round3 && $(PY) r78.py check && $(PY) r78.py fit && $(PY) r78.py gross && $(PY) r78.py test
	cd scripts/round3 && $(PY) r78report.py

round79:          ## round 79: the Nifty future timed by FII and client index futures positioning, fitted on 2012-20 (nothing qualified) -> results/round79/
	cd scripts/round3 && $(PY) r79.py download && $(PY) r79.py check && $(PY) r79.py fit && $(PY) r79.py gross && $(PY) r79.py test
	cd scripts/round3 && $(PY) r79report.py

round80:          ## round 80: the Nifty future following clients' index futures positioning, fitted on 2012-20, tested once on 2021-26 (fails) -> results/round80/
	cd scripts/round3 && $(PY) r80.py fit && $(PY) r80.py gross && $(PY) r80.py test
	cd scripts/round3 && $(PY) r80report.py

round81:          ## round 81: option to share trading and put to call trading in stock futures, fitted on 2010-20 (nothing qualified) -> results/round81/
	cd scripts/round3 && $(PY) r81.py read && $(PY) r81.py check && $(PY) r81.py fit && $(PY) r81.py gross && $(PY) r81.py test
	cd scripts/round3 && $(PY) r81report.py

round82:          ## round 82: price delay and steady trading in stock futures, fitted on 2011-20 (nothing qualified) -> results/round82/
	cd scripts/round3 && $(PY) r82.py check && $(PY) r82.py fit && $(PY) r82.py gross && $(PY) r82.py test
	cd scripts/round3 && $(PY) r82report.py

round83:          ## round 83: sell stock futures new to the F&O segment; the data check failed, so it stops there -> results/round83/
	cd scripts/round3 && $(PY) r83.py check
	cd scripts/round3 && $(PY) r83report.py

round84:          ## round 84: the Nifty future timed by the variance risk premium, fitted on 2010-20 (nothing qualified) -> results/round84/
	cd scripts/round3 && $(PY) r84.py check && $(PY) r84.py fit && $(PY) r84.py gross && $(PY) r84.py test
	cd scripts/round3 && $(PY) r84report.py

round85:          ## round 85: the Nifty future timed by its put skew and implied volatility term structure, fitted on 2011-20 (nothing qualified) -> results/round85/
	cd scripts/round3 && $(PY) r85.py read && $(PY) r85.py check && $(PY) r85.py fit && $(PY) r85.py gross && $(PY) r85.py test
	cd scripts/round3 && $(PY) r85report.py

round86:          ## round 86: the Nifty future timed by lagged oil and dollar index moves, fitted on 2010-20 (nothing qualified) -> results/round86/
	cd scripts/round3 && $(PY) r86.py download && $(PY) r86.py check && $(PY) r86.py fit && $(PY) r86.py gross && $(PY) r86.py test
	cd scripts/round3 && $(PY) r86report.py

round87:          ## round 87: signed rollover and build-up in stock futures, fitted on 2010-20 (nothing qualified) -> results/round87/
	cd scripts/round3 && $(PY) r87.py check && $(PY) r87.py fit && $(PY) r87.py gross && $(PY) r87.py test
	cd scripts/round3 && $(PY) r87report.py

round88:          ## round 88: a walk-forward learned combination of 28 stock-futures scores, fitted on 2014-20 (nothing qualified) -> results/round88/
	cd scripts/round3 && $(PY) r88.py features && $(PY) r88.py check && $(PY) r88.py fit && $(PY) r88.py gross && $(PY) r88.py test
	cd scripts/round3 && $(PY) r88report.py

round89:          ## round 89: last fortnight's winners in stock futures held to the next expiry, fitted on 2010-20 (nothing qualified) -> results/round89/
	cd scripts/round3 && $(PY) r89.py fit && $(PY) r89.py gross && $(PY) r89.py test
	cd scripts/round3 && $(PY) r89report.py

round90:          ## round 90: Nifty and Bank Nifty futures timed by fading a rich futures premium, fitted on 2011-20 (nothing qualified) -> results/round90/
	cd scripts/round3 && $(PY) r90.py check && $(PY) r90.py fit && $(PY) r90.py gross && $(PY) r90.py test
	cd scripts/round3 && $(PY) r90report.py

round91:          ## round 91: the Nifty future timed by the average correlation of its stocks, fitted on 2011-20 (nothing qualified) -> results/round91/
	cd scripts/round3 && $(PY) r91.py check && $(PY) r91.py fit && $(PY) r91.py gross && $(PY) r91.py test
	cd scripts/round3 && $(PY) r91report.py

round92:          ## round 92: futures open interest against share trading in stock futures, fitted on 2010-20 (nothing qualified) -> results/round92/
	cd scripts/round3 && $(PY) r92.py check && $(PY) r92.py fit && $(PY) r92.py gross && $(PY) r92.py test
	cd scripts/round3 && $(PY) r92report.py

round93:          ## round 93: the Nifty future timed by foreign investors' monthly flows, fitted on 2010-20 (nothing qualified) -> results/round93/
	cd scripts/round3 && $(PY) r93.py download && $(PY) r93.py check && $(PY) r93.py fit && $(PY) r93.py gross && $(PY) r93.py test
	cd scripts/round3 && $(PY) r93report.py

round94:          ## round 94: the Nifty future timed by the tone and conflict of GDELT's news about India, fitted on 2014-20 (nothing qualified) -> results/round94/
	cd scripts/round3 && $(PY) r94.py download && $(PY) r94.py check && $(PY) r94.py fit && $(PY) r94.py gross && $(PY) r94.py test
	cd scripts/round3 && $(PY) r94report.py

round95:          ## round 95: the Nifty future timed by lagged US 10-year yield moves, fitted on 2010-20 (nothing qualified) -> results/round95/
	cd scripts/round3 && $(PY) r95.py download && $(PY) r95.py check && $(PY) r95.py fit && $(PY) r95.py gross && $(PY) r95.py test
	cd scripts/round3 && $(PY) r95report.py

round96:          ## round 96: attention shocks and neglected shares from Wikipedia page views, fitted on 2016-20 (nothing qualified) -> results/round96/
	cd scripts/round3 && for i in shock neglect; do $(PY) r96.py check $$i && $(PY) r96.py fit $$i && $(PY) r96.py gross $$i && $(PY) r96.py test $$i; done
	cd scripts/round3 && $(PY) r96report.py

round97:          ## round 97: news tone and little news from GDELT's Global Knowledge Graph, fitted on 2016-20 (nothing qualified) -> results/round97/
	cd scripts/round3 && for i in tone quiet; do $(PY) r97.py check $$i && $(PY) r97.py fit $$i && $(PY) r97.py gross $$i && $(PY) r97.py test $$i; done
	cd scripts/round3 && $(PY) r97report.py

round98:          ## round 98: fading retail enthusiasm, overnight moves, attention shocks and news tone together, fitted on 2016-20 (nothing qualified) -> results/round98/
	cd scripts/round3 && $(PY) r98.py check && $(PY) r98.py fit && $(PY) r98.py gross && $(PY) r98.py test
	cd scripts/round3 && $(PY) r98report.py

round99:          ## round 99: big moves drift with news and reverse without it, GDELT news, fitted on 2016-20 (nothing qualified) -> results/round99/
	cd scripts/round3 && $(PY) r99.py check && $(PY) r99.py fit && $(PY) r99.py gross && $(PY) r99.py test
	cd scripts/round3 && $(PY) r99report.py

round100:          ## round 100: hedged short straddles on Wikipedia attention shocks, fitted on 2016-20 (nothing qualified) -> results/round100/
	cd scripts/round3 && $(PY) r100.py fit && $(PY) r100.py gross
	cd scripts/round3 && $(PY) r100report.py

round101:          ## round 101: business-group spillovers, fitted on 2016-20 (nothing qualified) -> results/round101/
	cd scripts/round3 && $(PY) r101.py check && $(PY) r101.py fit && $(PY) r101.py gross && $(PY) r101.py test
	cd scripts/round3 && $(PY) r101report.py

round102:          ## round 102: the slope of stock option implied volatility (data check failed) -> results/round102/
	cd scripts/round3 && $(PY) r102.py check

round103:          ## round 103: high dividend yield -> results/round103/
	cd scripts/round3 && $(PY) r103.py check
	cd scripts/round3 && $(PY) r103.py fit
	cd scripts/round3 && $(PY) r103.py gross
	cd scripts/round3 && $(PY) r103report.py

round104:          ## round 104: shares linked in the news -> results/round104/
	cd scripts/round3 && $(PY) r104.py check
	cd scripts/round3 && $(PY) r104.py fit
	cd scripts/round3 && $(PY) r104.py gross
	cd scripts/round3 && $(PY) r104report.py

round105:          ## round 105: selling index straddles overnight -> results/round105/
	cd scripts/round3 && $(PY) r105.py check
	cd scripts/round3 && $(PY) r105.py fit
	cd scripts/round3 && $(PY) r105report.py

round106:          ## round 106: selling index straddles over weekends -> results/round106/
	cd scripts/round3 && $(PY) r106.py check
	cd scripts/round3 && $(PY) r106.py fit
	cd scripts/round3 && $(PY) r106report.py

round107:          ## round 107: uncertainty about a share's volatility -> results/round107/
	cd scripts/round3 && $(PY) r107.py check
	cd scripts/round3 && $(PY) r107.py fit
	cd scripts/round3 && $(PY) r107.py gross
	cd scripts/round3 && $(PY) r107report.py

round108:          ## round 108: dividend growth -> results/round108/
	cd scripts/round3 && $(PY) r108.py check
	cd scripts/round3 && $(PY) r108.py fit
	cd scripts/round3 && $(PY) r108.py gross
	cd scripts/round3 && $(PY) r108report.py

round109:          ## round 109: selling out-of-the-money stock strangles -> results/round109/
	cd scripts/round3 && $(PY) r109.py fit
	cd scripts/round3 && $(PY) r109.py gross
	cd scripts/round3 && $(PY) r109report.py

round110:          ## round 110: credit-rating news -> results/round110/
	cd scripts/round3 && $(PY) r110.py check
	cd scripts/round3 && $(PY) r110.py fit
	cd scripts/round3 && $(PY) r110.py gross
	cd scripts/round3 && $(PY) r110report.py

round111:          ## round 111: news with regulators and investigators -> results/round111/
	cd scripts/round3 && $(PY) r111.py check
	cd scripts/round3 && $(PY) r111.py fit
	cd scripts/round3 && $(PY) r111.py gross
	cd scripts/round3 && $(PY) r111report.py

round112:          ## round 112: speculative call buying -> results/round112/
	cd scripts/round3 && $(PY) r112.py check
	cd scripts/round3 && $(PY) r112.py fit
	cd scripts/round3 && $(PY) r112.py gross
	cd scripts/round3 && $(PY) r112.py test
	cd scripts/round3 && $(PY) r112report.py

round113:          ## round 113: implied volatility against its own year (data check failed) -> results/round113/
	cd scripts/round3 && $(PY) r113.py check

round114:          ## round 114: selling index straddles at the open of expiry day -> results/round114/
	cd scripts/round3 && $(PY) r114.py check
	cd scripts/round3 && $(PY) r114.py fit
	cd scripts/round3 && $(PY) r114report.py

round115:          ## round 115: expiry-day straddles on both indexes together -> results/round115/
	cd scripts/round3 && $(PY) r115.py fit
	cd scripts/round3 && $(PY) r115report.py

round116:          ## round 116: physical momentum -> results/round116/
	cd scripts/round3 && $(PY) r116.py check
	cd scripts/round3 && $(PY) r116.py fit
	cd scripts/round3 && $(PY) r116.py gross
	cd scripts/round3 && $(PY) r116report.py

round117:          ## round 117: news network degree -> results/round117/
	cd scripts/round3 && $(PY) r117.py check
	cd scripts/round3 && $(PY) r117.py fit
	cd scripts/round3 && $(PY) r117.py gross
	cd scripts/round3 && $(PY) r117report.py

round118:          ## round 118: fading joint news coverage -> results/round118/
	cd scripts/round3 && $(PY) r118.py fit
	cd scripts/round3 && $(PY) r118.py gross
	cd scripts/round3 && $(PY) r118report.py

round119:          ## round 119: short index strangles in the last three days -> results/round119/
	cd scripts/round3 && $(PY) r119.py check
	cd scripts/round3 && $(PY) r119.py fit
	cd scripts/round3 && $(PY) r119.py test
	cd scripts/round3 && $(PY) r119report.py

round120:          ## round 120: promoter deals and buybacks in the news -> results/round120/
	cd scripts/round3 && $(PY) r120.py check
	cd scripts/round3 && $(PY) r120.py fit
	cd scripts/round3 && $(PY) r120.py gross
	cd scripts/round3 && $(PY) r120.py test
	cd scripts/round3 && $(PY) r120report.py

round121:          ## round 121: buying stock futures after a large one-month fall -> results/round121/
	cd scripts/round3 && $(PY) r121.py check
	cd scripts/round3 && $(PY) r121.py fit
	cd scripts/round3 && $(PY) r121.py gross
	cd scripts/round3 && $(PY) r121report.py

round122:          ## round 122: timing the Nifty from who holds index options -> results/round122/
	cd scripts/round3 && $(PY) r122.py check
	cd scripts/round3 && $(PY) r122.py fit
	cd scripts/round3 && $(PY) r122.py gross
	cd scripts/round3 && $(PY) r122report.py

round123:          ## round 123: selling straddles where option buyers have kept losing -> results/round123/
	cd scripts/round3 && $(PY) r123.py check
	cd scripts/round3 && $(PY) r123.py fit
	cd scripts/round3 && $(PY) r123.py gross
	cd scripts/round3 && $(PY) r123report.py

round124:          ## round 124: cash-and-carry on the dearest stock futures -> results/round124/
	cd scripts/round3 && $(PY) r124.py check
	cd scripts/round3 && $(PY) r124.py fit
	cd scripts/round3 && $(PY) r124.py gross
	cd scripts/round3 && $(PY) r124report.py

round125:          ## round 125: the dearest futures' carry, with the shares kept -> results/round125/
	cd scripts/round3 && $(PY) r125.py check
	cd scripts/round3 && $(PY) r125.py fit
	cd scripts/round3 && $(PY) r125.py gross
	cd scripts/round3 && $(PY) r125report.py

round126:          ## round 126: stocks on the edge of the market's network -> results/round126/
	cd scripts/round3 && $(PY) r126.py check
	cd scripts/round3 && $(PY) r126report.py

round127:          ## round 127: order wins in the news -> results/round127/
	cd scripts/round3 && $(PY) r127.py check
	cd scripts/round3 && $(PY) r127.py fit
	cd scripts/round3 && $(PY) r127.py gross
	cd scripts/round3 && $(PY) r127report.py

round128:          ## round 128: brokers' upgrades and downgrades in the news -> results/round128/
	cd scripts/round3 && $(PY) r128.py check
	cd scripts/round3 && $(PY) r128report.py

round129:          ## round 129: buying after brokers' upgrades -> results/round129/
	cd scripts/round3 && $(PY) r129.py check
	cd scripts/round3 && $(PY) r129.py fit
	cd scripts/round3 && $(PY) r129.py gross
	cd scripts/round3 && $(PY) r129report.py

round130:          ## round 130: bonus issues and stock splits in the news -> results/round130/
	cd scripts/round3 && $(PY) r130.py check
	cd scripts/round3 && $(PY) r130report.py

round131:          ## round 131: the overnight tug of war -> results/round131/
	cd scripts/round3 && $(PY) r131.py check
	cd scripts/round3 && $(PY) r131.py fit
	cd scripts/round3 && $(PY) r131.py gross
	cd scripts/round3 && $(PY) r131report.py

round132:          ## round 132: rising against falling average trade size -> results/round132/
	cd scripts/round3 && $(PY) r132.py check
	cd scripts/round3 && $(PY) r132.py fit
	cd scripts/round3 && $(PY) r132.py gross
	cd scripts/round3 && $(PY) r132report.py

round133:          ## round 133: the trend factor -> results/round133/
	cd scripts/round3 && $(PY) r133.py check
	cd scripts/round3 && $(PY) r133.py fit
	cd scripts/round3 && $(PY) r133.py gross
	cd scripts/round3 && $(PY) r133report.py

round134:          ## round 134: reversal among drifting shares -> results/round134/
	cd scripts/round3 && $(PY) r134.py check
	cd scripts/round3 && $(PY) r134report.py

round135:          ## round 135: Nifty ETFs bought at a discount -> results/round135/
	cd scripts/round3 && $(PY) r135.py check
	cd scripts/round3 && $(PY) r135report.py

round136:          ## round 136: call against put open-interest growth -> results/round136/
	cd scripts/round3 && $(PY) r136.py parse
	cd scripts/round3 && $(PY) r136.py check
	cd scripts/round3 && $(PY) r136.py fit
	cd scripts/round3 && $(PY) r136.py gross
	cd scripts/round3 && $(PY) r136.py test
	cd scripts/round3 && $(PY) r136report.py

round137:          ## round 137: selling new stock-futures entrants -> results/round137/
	cd scripts/round3 && $(PY) r137.py check
	cd scripts/round3 && $(PY) r137report.py

round138:          ## round 138: timing the Nifty with cross-sectional tail risk -> results/round138/
	cd scripts/round3 && $(PY) r138.py check
	cd scripts/round3 && $(PY) r138.py fit
	cd scripts/round3 && $(PY) r138.py gross
	cd scripts/round3 && $(PY) r138report.py

round139:          ## round 139: the Nifty after low tail risk -> results/round139/
	cd scripts/round3 && $(PY) r139.py fit
	cd scripts/round3 && $(PY) r139.py gross
	cd scripts/round3 && $(PY) r139.py test
	cd scripts/round3 && $(PY) r139report.py

round140:          ## round 140: option-active stock futures in the expiry week -> results/round140/
	cd scripts/round3 && $(PY) r136.py parse
	cd scripts/round3 && $(PY) r140.py check
	cd scripts/round3 && $(PY) r140.py fit
	cd scripts/round3 && $(PY) r140.py gross
	cd scripts/round3 && $(PY) r140report.py

round141:          ## round 141: selling option-active stock futures in the expiry week -> results/round141/
	cd scripts/round3 && $(PY) r141.py fit
	cd scripts/round3 && $(PY) r141.py gross
	cd scripts/round3 && $(PY) r141report.py

round142:          ## round 142: option-active stock futures in the week after expiry -> results/round142/
	cd scripts/round3 && $(PY) r142.py check
	cd scripts/round3 && $(PY) r142.py fit
	cd scripts/round3 && $(PY) r142.py gross
	cd scripts/round3 && $(PY) r142report.py

round143:          ## round 143: option-quiet against option-active stock futures, held all month -> results/round143/
	cd scripts/round3 && $(PY) r143.py fit
	cd scripts/round3 && $(PY) r143.py gross
	cd scripts/round3 && $(PY) r143.py test
	cd scripts/round3 && $(PY) r143report.py

round144:          ## round 144: the tone of quarterly-results news -> results/round144/
	cd scripts/round3 && $(PY) r144.py check
	cd scripts/round3 && $(PY) r144.py fit
	cd scripts/round3 && $(PY) r144.py gross
	cd scripts/round3 && $(PY) r144report.py

round145:          ## round 145: drift after the price reaction to quarterly results -> results/round145/
	cd scripts/round3 && $(PY) r145.py check
	cd scripts/round3 && $(PY) r145report.py

round146:          ## round 146: peer momentum from return-based industries -> results/round146/
	cd scripts/round3 && $(PY) r146.py check
	cd scripts/round3 && $(PY) r146.py fit
	cd scripts/round3 && $(PY) r146.py gross
	cd scripts/round3 && $(PY) r146report.py

round147:          ## round 147: following proprietary desks in index futures -> results/round147/
	cd scripts/round3 && $(PY) r147.py check
	cd scripts/round3 && $(PY) r147.py fit
	cd scripts/round3 && $(PY) r147.py gross
	cd scripts/round3 && $(PY) r147report.py

round148:          ## round 148: continuing overreaction -> results/round148/
	cd scripts/round3 && $(PY) r148.py check
	cd scripts/round3 && $(PY) r148.py fit
	cd scripts/round3 && $(PY) r148.py gross
	cd scripts/round3 && $(PY) r148report.py

round149:          ## round 149: closes below the day's midpoint -> results/round149/
	cd scripts/round3 && $(PY) r149.py check
	cd scripts/round3 && $(PY) r149.py fit
	cd scripts/round3 && $(PY) r149.py gross
	cd scripts/round3 && $(PY) r149report.py

round150:          ## round 150: sensitivity to India VIX -> results/round150/
	cd scripts/round3 && $(PY) r150.py check
	cd scripts/round3 && $(PY) r150.py fit
	cd scripts/round3 && $(PY) r150.py gross
	cd scripts/round3 && $(PY) r150report.py

round151:          ## round 151: salience theory -> results/round151/
	cd scripts/round3 && $(PY) r151.py check
	cd scripts/round3 && $(PY) r151.py fit
	cd scripts/round3 && $(PY) r151.py gross
	cd scripts/round3 && $(PY) r151report.py

round152:          ## round 152: timing the Nifty with return dispersion -> results/round152/
	cd scripts/round3 && $(PY) r152.py check
	cd scripts/round3 && $(PY) r152.py fit
	cd scripts/round3 && $(PY) r152.py gross
	cd scripts/round3 && $(PY) r152report.py

round153:          ## round 153: timing the Nifty with the 52-week and record highs -> results/round153/
	cd scripts/round3 && $(PY) r153.py check
	cd scripts/round3 && $(PY) r153.py fit
	cd scripts/round3 && $(PY) r153.py gross
	cd scripts/round3 && $(PY) r153report.py

round154:          ## round 154: the busy month a year ago -> results/round154/
	cd scripts/round3 && $(PY) r154.py check
	cd scripts/round3 && $(PY) r154.py fit
	cd scripts/round3 && $(PY) r154.py gross
	cd scripts/round3 && $(PY) r154report.py

round155:          ## round 155: liquidity risk -> results/round155/
	cd scripts/round3 && $(PY) r155.py check
	cd scripts/round3 && $(PY) r155.py fit
	cd scripts/round3 && $(PY) r155.py gross
	cd scripts/round3 && $(PY) r155report.py

round156:          ## round 156: shares that hold up when liquidity dries up -> results/round156/
	cd scripts/round3 && $(PY) r156.py fit
	cd scripts/round3 && $(PY) r156.py gross
	cd scripts/round3 && $(PY) r156.py test
	cd scripts/round3 && $(PY) r156report.py

round157:          ## round 157: late-day price pressure -> results/round157/
	cd scripts/round3 && $(PY) r157.py check
	cd scripts/round3 && $(PY) r157.py fit
	cd scripts/round3 && $(PY) r157.py gross
	cd scripts/round3 && $(PY) r157report.py

round158:          ## round 158: the trend in trading activity -> results/round158/
	cd scripts/round3 && $(PY) r158.py check
	cd scripts/round3 && $(PY) r158.py fit
	cd scripts/round3 && $(PY) r158.py gross
	cd scripts/round3 && $(PY) r158report.py

round159:          ## round 159: slow reaction to the rupee -> results/round159/
	cd scripts/round3 && $(PY) r159.py check
	cd scripts/round3 && $(PY) r159.py fit
	cd scripts/round3 && $(PY) r159.py gross
	cd scripts/round3 && $(PY) r159report.py

round160:          ## round 160: continuing overreaction in the 200 most traded shares -> results/round160/
	cd scripts/round3 && $(PY) r160.py check
	cd scripts/round3 && $(PY) r160.py fit
	cd scripts/round3 && $(PY) r160.py gross
	cd scripts/round3 && $(PY) r160report.py

round161:          ## round 161: drift after the biggest trading day -> results/round161/
	cd scripts/round3 && $(PY) r161.py check
	cd scripts/round3 && $(PY) r161.py fit
	cd scripts/round3 && $(PY) r161.py gross
	cd scripts/round3 && $(PY) r161report.py

round162:          ## round 162: buying the biggest falls on heavy trading -> results/round162/
	cd scripts/round3 && $(PY) r162.py fit
	cd scripts/round3 && $(PY) r162.py gross
	cd scripts/round3 && $(PY) r162report.py

round163:          ## round 163: selling stock futures after a day of very heavy trading -> results/round163/
	cd scripts/round3 && $(PY) r163.py fit
	cd scripts/round3 && $(PY) r163.py gross
	cd scripts/round3 && $(PY) r163report.py

round164:          ## round 164: buying shares with no day of heavy trading -> results/round164/
	cd scripts/round3 && $(PY) r164.py check
	cd scripts/round3 && $(PY) r164.py fit
	cd scripts/round3 && $(PY) r164.py gross
	cd scripts/round3 && $(PY) r164.py baseline
	cd scripts/round3 && $(PY) r164report.py

round165:          ## round 165: timing the Nifty with policy uncertainty in the news -> results/round165/
	cd scripts/round3 && $(PY) r165.py check
	cd scripts/round3 && $(PY) r165.py fit
	cd scripts/round3 && $(PY) r165.py gross
	cd scripts/round3 && $(PY) r165report.py

round166:          ## round 166: selling stock futures after a jump on heavy trading -> results/round166/
	cd scripts/round3 && $(PY) r166.py fit
	cd scripts/round3 && $(PY) r166.py gross
	cd scripts/round3 && $(PY) r166.py test
	cd scripts/round3 && $(PY) r166report.py

round167:          ## round 167: closes above the day's midpoint, ranked against beta -> results/round167/
	cd scripts/round3 && $(PY) r167.py check
	cd scripts/round3 && $(PY) r167.py fit
	cd scripts/round3 && $(PY) r167.py gross
	cd scripts/round3 && $(PY) r167report.py

round168:          ## round 168: return kurtosis -> results/round168/
	cd scripts/round3 && $(PY) r168.py check
	cd scripts/round3 && $(PY) r168.py fit
	cd scripts/round3 && $(PY) r168.py gross
	cd scripts/round3 && $(PY) r168report.py

round169:          ## round 169: the call-put information ratio -> results/round169/
	cd scripts/round3 && $(PY) r169.py check
	cd scripts/round3 && $(PY) r169.py fit
	cd scripts/round3 && $(PY) r169.py gross
	cd scripts/round3 && $(PY) r169report.py

round170:          ## round 170: four weak fit-year signals combined -> results/round170/
	cd scripts/round3 && $(PY) r170.py check
	cd scripts/round3 && $(PY) r170.py fit
	cd scripts/round3 && $(PY) r170.py gross
	cd scripts/round3 && $(PY) r170report.py

round171:          ## round 171: the four weak signals combined, ranked against beta -> results/round171/
	cd scripts/round3 && $(PY) r171.py check
	cd scripts/round3 && $(PY) r171.py fit
	cd scripts/round3 && $(PY) r171.py gross
	cd scripts/round3 && $(PY) r171report.py

round172:          ## round 172: momentum ranked against beta -> results/round172/
	cd scripts/round3 && $(PY) r172.py check
	cd scripts/round3 && $(PY) r172.py fit
	cd scripts/round3 && $(PY) r172.py gross
	cd scripts/round3 && $(PY) r172report.py

round173:          ## round 173: momentum in a book with equal betas on both sides -> results/round173/
	cd scripts/round3 && $(PY) r173.py fit
	cd scripts/round3 && $(PY) r173.py gross
	cd scripts/round3 && $(PY) r173report.py

round174:          ## round 174: reversal within return-based industries -> results/round174/
	cd scripts/round3 && $(PY) r174.py check
	cd scripts/round3 && $(PY) r174.py fit
	cd scripts/round3 && $(PY) r174.py gross
	cd scripts/round3 && $(PY) r174report.py

round175:          ## round 175: timing the Nifty with the market's delivery share -> results/round175/
	cd scripts/round3 && $(PY) r175.py check
	cd scripts/round3 && $(PY) r175.py fit
	cd scripts/round3 && $(PY) r175.py gross
	cd scripts/round3 && $(PY) r175report.py

round176:          ## round 176: timing the Nifty with market turnover -> results/round176/
	cd scripts/round3 && $(PY) r176.py check
	cd scripts/round3 && $(PY) r176.py fit
	cd scripts/round3 && $(PY) r176.py gross
	cd scripts/round3 && $(PY) r176report.py

round177:          ## round 177: timing the Nifty with average skewness -> results/round177/
	cd scripts/round3 && $(PY) r177.py check
	cd scripts/round3 && $(PY) r177.py fit
	cd scripts/round3 && $(PY) r177.py gross
	cd scripts/round3 && $(PY) r177report.py

round178:          ## round 178: timing the Nifty with average stock variance -> results/round178/
	cd scripts/round3 && $(PY) r178.py check
	cd scripts/round3 && $(PY) r178.py fit
	cd scripts/round3 && $(PY) r178.py gross
	cd scripts/round3 && $(PY) r178report.py

round179:          ## round 179: daytime reversal -> results/round179/
	cd scripts/round3 && $(PY) r179.py check
	cd scripts/round3 && $(PY) r179.py fit
	cd scripts/round3 && $(PY) r179.py gross
	cd scripts/round3 && $(PY) r179report.py

round180:          ## round 180: timing the Nifty with its overnight returns -> results/round180/
	cd scripts/round3 && $(PY) r180.py check
	cd scripts/round3 && $(PY) r180.py fit
	cd scripts/round3 && $(PY) r180.py gross
	cd scripts/round3 && $(PY) r180report.py

round181:          ## round 181: following domestic institutions in index futures -> results/round181/
	cd scripts/round3 && $(PY) r181.py check
	cd scripts/round3 && $(PY) r181.py fit
	cd scripts/round3 && $(PY) r181.py gross
	cd scripts/round3 && $(PY) r181.py test
	cd scripts/round3 && $(PY) r181report.py

round182:          ## round 182: FIIs' stock futures positions as a market signal -> results/round182/
	cd scripts/round3 && $(PY) r182.py check
	cd scripts/round3 && $(PY) r182.py fit
	cd scripts/round3 && $(PY) r182.py gross
	cd scripts/round3 && $(PY) r182report.py

round183:          ## round 183: following foreign investors' daily flows -> results/round183/ (downloads NSDL's daily pages)
	cd scripts/round3 && $(PY) fpidaily.py
	cd scripts/round3 && $(PY) r183.py check
	cd scripts/round3 && $(PY) r183.py fit
	cd scripts/round3 && $(PY) r183.py gross
	cd scripts/round3 && $(PY) r183report.py

round184:          ## round 184: buying the tax year's biggest losers -> results/round184/
	cd scripts/round3 && $(PY) r184.py check
	cd scripts/round3 && $(PY) r184.py fit
	cd scripts/round3 && $(PY) r184.py gross
	cd scripts/round3 && $(PY) r184report.py

round185:          ## round 185: shares locked at their upper price limit -> results/round185/
	cd scripts/round3 && $(PY) r185.py check
	cd scripts/round3 && $(PY) r185report.py

round186:          ## round 186: locked upper closes, 5-purchase data check -> results/round186/
	cd scripts/round3 && $(PY) r186.py check
	cd scripts/round3 && $(PY) r186.py fit
	cd scripts/round3 && $(PY) r186.py gross
	cd scripts/round3 && $(PY) r186report.py

round187:          ## round 187: buying after a locked lower close -> results/round187/
	cd scripts/round3 && $(PY) r187.py check
	cd scripts/round3 && $(PY) r187report.py

round188:          ## round 188: a learned map from last month's daily returns -> results/round188/
	cd scripts/round3 && $(PY) r188.py check
	cd scripts/round3 && $(PY) r188.py fit
	cd scripts/round3 && $(PY) r188.py gross
	cd scripts/round3 && $(PY) r188report.py

round189:          ## round 189: timing the Nifty with locked upper closes -> results/round189/
	cd scripts/round3 && $(PY) r189.py check
	cd scripts/round3 && $(PY) r189.py fit
	cd scripts/round3 && $(PY) r189.py gross
	cd scripts/round3 && $(PY) r189report.py

round190:          ## round 190: fading FPI daily flows, held longer -> results/round190/
	cd scripts/round3 && $(PY) r190.py check
	cd scripts/round3 && $(PY) r190.py fit
	cd scripts/round3 && $(PY) r190.py gross
	cd scripts/round3 && $(PY) r190report.py

round191:          ## round 191: fading only extreme weeks of FPI flows -> results/round191/
	cd scripts/round3 && $(PY) r191.py check
	cd scripts/round3 && $(PY) r191.py fit
	cd scripts/round3 && $(PY) r191.py gross
	cd scripts/round3 && $(PY) r191report.py

round192:          ## round 192: long-term winners in stock futures -> results/round192/
	cd scripts/round3 && $(PY) r192.py check
	cd scripts/round3 && $(PY) r192.py fit
	cd scripts/round3 && $(PY) r192.py gross
	cd scripts/round3 && $(PY) r192report.py

round193:          ## round 193: timing the Nifty with the US VIX -> results/round193/ (downloads the VIX from Yahoo)
	cd scripts/round3 && $(PY) r193.py check
	cd scripts/round3 && $(PY) r193.py fit
	cd scripts/round3 && $(PY) r193.py gross
	cd scripts/round3 && $(PY) r193report.py

round194:          ## round 194: nominal price illusion in stock futures -> results/round194/
	cd scripts/round3 && $(PY) r194.py check
	cd scripts/round3 && $(PY) r194.py fit
	cd scripts/round3 && $(PY) r194.py gross
	cd scripts/round3 && $(PY) r194.py test
	cd scripts/round3 && $(PY) r194report.py

round195:          ## round 195: the Supertrend rule on Nifty futures -> results/round195/
	cd scripts/round3 && $(PY) r195.py check
	cd scripts/round3 && $(PY) r195.py fit
	cd scripts/round3 && $(PY) r195.py gross
	cd scripts/round3 && $(PY) r195report.py

round196:          ## round 196: the 2-day RSI pullback rule on Nifty futures -> results/round196/
	cd scripts/round3 && $(PY) r196.py check
	cd scripts/round3 && $(PY) r196.py fit
	cd scripts/round3 && $(PY) r196.py gross
	cd scripts/round3 && $(PY) r196report.py

round197:          ## round 197: long-term winners against their industry -> results/round197/
	cd scripts/round3 && $(PY) r197.py check
	cd scripts/round3 && $(PY) r197.py fit
	cd scripts/round3 && $(PY) r197.py gross
	cd scripts/round3 && $(PY) r197report.py

round198:          ## round 198: timing the Nifty with market breadth -> results/round198/
	cd scripts/round3 && $(PY) r198.py check
	cd scripts/round3 && $(PY) r198report.py

round199:          ## round 199: market breadth with a 5,000 share-day floor -> results/round199/
	cd scripts/round3 && $(PY) r199.py check
	cd scripts/round3 && $(PY) r199.py fit
	cd scripts/round3 && $(PY) r199.py gross
	cd scripts/round3 && $(PY) r199report.py

round200:          ## round 200: the quarter's losers in the next quarter's first week -> results/round200/
	cd scripts/round3 && $(PY) r200.py check
	cd scripts/round3 && $(PY) r200.py fit
	cd scripts/round3 && $(PY) r200.py gross
	cd scripts/round3 && $(PY) r200report.py

round201:          ## round 201: month losers in stock futures, first week of the next month -> results/round201/
	cd scripts/round3 && $(PY) r201.py check
	cd scripts/round3 && $(PY) r201.py fit
	cd scripts/round3 && $(PY) r201.py gross
	cd scripts/round3 && $(PY) r201report.py

round202:          ## round 202: quarter losers held two weeks or a month -> results/round202/
	cd scripts/round3 && $(PY) r202.py check
	cd scripts/round3 && $(PY) r202.py fit
	cd scripts/round3 && $(PY) r202.py gross
	cd scripts/round3 && $(PY) r202report.py

round203:          ## round 203: quarter losers among all liquid NSE shares -> results/round203/
	cd scripts/round3 && $(PY) r203.py check
	cd scripts/round3 && $(PY) r203.py fit
	cd scripts/round3 && $(PY) r203.py gross
	cd scripts/round3 && $(PY) r203report.py

round204:          ## round 204: timing the Nifty with FPI daily bond flows -> results/round204/
	cd scripts/round3 && $(PY) r204.py check
	cd scripts/round3 && $(PY) r204.py fit
	cd scripts/round3 && $(PY) r204.py gross
	cd scripts/round3 && $(PY) r204report.py

round205:          ## round 205: timing the Nifty with FPI primary-market buying -> results/round205/
	cd scripts/round3 && $(PY) r205.py check
	cd scripts/round3 && $(PY) r205.py fit
	cd scripts/round3 && $(PY) r205.py gross
	cd scripts/round3 && $(PY) r205report.py

round206:          ## round 206: timing the Nifty with the number of new listings -> results/round206/
	cd scripts/round3 && $(PY) r206.py check
	cd scripts/round3 && $(PY) r206.py fit
	cd scripts/round3 && $(PY) r206.py gross
	cd scripts/round3 && $(PY) r206report.py

round207:          ## round 207: timing the Nifty with the rupee's last month -> results/round207/
	cd scripts/round3 && $(PY) r207.py check
	cd scripts/round3 && $(PY) r207.py fit
	cd scripts/round3 && $(PY) r207.py gross
	cd scripts/round3 && $(PY) r207report.py

round208:          ## round 208: timing the Nifty with implied correlation -> results/round208/
	cd scripts/round3 && $(PY) r208.py check
	cd scripts/round3 && $(PY) r208report.py

round209:          ## round 209: implied correlation, carried over days with no file -> results/round209/
	cd scripts/round3 && $(PY) r209.py check
	cd scripts/round3 && $(PY) r209.py fit
	cd scripts/round3 && $(PY) r209.py gross
	cd scripts/round3 && $(PY) r209report.py

round210:          ## round 210: selling stock futures after equity-raising news -> results/round210/
	cd scripts/round3 && $(PY) r210.py check
	cd scripts/round3 && $(PY) r210.py fit
	cd scripts/round3 && $(PY) r210.py gross
	cd scripts/round3 && $(PY) r210.py test
	cd scripts/round3 && $(PY) r210report.py

round211:          ## round 211: timing the Nifty with the tone of all quarterly-results news -> results/round211/
	cd scripts/round3 && $(PY) r211.py check
	cd scripts/round3 && $(PY) r211.py fit
	cd scripts/round3 && $(PY) r211.py gross
	cd scripts/round3 && $(PY) r211.py test
	cd scripts/round3 && $(PY) r211report.py

round212:          ## round 212: India against emerging markets, as a sign for the Nifty -> results/round212/
	cd scripts/round3 && $(PY) r212.py check
	cd scripts/round3 && $(PY) r212.py fit
	cd scripts/round3 && $(PY) r212.py gross
	cd scripts/round3 && $(PY) r212report.py

round213:          ## round 213: India against emerging markets, turned round -> results/round213/
	cd scripts/round3 && $(PY) r213.py check
	cd scripts/round3 && $(PY) r213.py fit
	cd scripts/round3 && $(PY) r213.py gross
	cd scripts/round3 && $(PY) r213report.py

round214:          ## round 214: timing the Nifty with the US yield curve -> results/round214/
	cd scripts/round3 && $(PY) r214.py check
	cd scripts/round3 && $(PY) r214.py fit
	cd scripts/round3 && $(PY) r214.py gross
	cd scripts/round3 && $(PY) r214report.py

round215:          ## round 215: timing the Nifty with the copper-to-gold ratio -> results/round215/
	cd scripts/round3 && $(PY) r215.py check
	cd scripts/round3 && $(PY) r215.py fit
	cd scripts/round3 && $(PY) r215.py gross
	cd scripts/round3 && $(PY) r215report.py

round216:          ## round 216: timing the Nifty with US credit -> results/round216/
	cd scripts/round3 && $(PY) r216.py check
	cd scripts/round3 && $(PY) r216.py fit
	cd scripts/round3 && $(PY) r216.py gross
	cd scripts/round3 && $(PY) r216report.py

round217:          ## round 217: selling stock futures after news of a top officer or director leaving -> results/round217/
	cd scripts/round3 && $(PY) r217.py check
	cd scripts/round3 && $(PY) r217.py fit
	cd scripts/round3 && $(PY) r217.py gross
	cd scripts/round3 && $(PY) r217report.py

round218:          ## round 218: selling stock futures after news of capacity expansion -> results/round218/
	cd scripts/round3 && $(PY) r218.py check
	cd scripts/round3 && $(PY) r218.py fit
	cd scripts/round3 && $(PY) r218.py gross
	cd scripts/round3 && $(PY) r218report.py

round219:          ## round 219: the skew premium in Nifty options -> results/round219/
	cd scripts/round3 && $(PY) r219.py check
	cd scripts/round3 && $(PY) r219.py fit
	cd scripts/round3 && $(PY) r219.py gross
	cd scripts/round3 && $(PY) r219report.py

round220:          ## round 220: selling the front of the Nifty volatility curve -> results/round220/
	cd scripts/round3 && $(PY) r220.py check
	cd scripts/round3 && $(PY) r220report.py

round221:          ## round 221: the Nifty calendar spread, each leg at its own at-the-money strike -> results/round221/
	cd scripts/round3 && $(PY) r221.py check
	cd scripts/round3 && $(PY) r221.py fit
	cd scripts/round3 && $(PY) r221.py gross
	cd scripts/round3 && $(PY) r221report.py

round222:          ## round 222: prospect theory value in stock futures -> results/round222/
	cd scripts/round3 && $(PY) r222.py check
	cd scripts/round3 && $(PY) r222.py fit
	cd scripts/round3 && $(PY) r222.py gross
	cd scripts/round3 && $(PY) r222report.py

round223:          ## round 223: the Nifty skew premium, three months at a time -> results/round223/
	cd scripts/round3 && $(PY) r223.py check
	cd scripts/round3 && $(PY) r223.py fit
	cd scripts/round3 && $(PY) r223.py gross
	cd scripts/round3 && $(PY) r223report.py

round224:          ## round 224: the skew premium in Bank Nifty options -> results/round224/
	cd scripts/round3 && $(PY) r224.py check
	cd scripts/round3 && $(PY) r224.py fit
	cd scripts/round3 && $(PY) r224.py gross
	cd scripts/round3 && $(PY) r224report.py

round225:          ## round 225: buying stock futures in the month their results are due -> results/round225/
	cd scripts/round3 && $(PY) r225.py check
	cd scripts/round3 && $(PY) r225.py fit
	cd scripts/round3 && $(PY) r225.py gross
	cd scripts/round3 && $(PY) r225report.py

round226:          ## round 226: the Nifty and Bank Nifty skew premiums held together -> results/round226/
	cd scripts/round3 && $(PY) r226.py check
	cd scripts/round3 && $(PY) r226.py fit
	cd scripts/round3 && $(PY) r226.py gross
	cd scripts/round3 && $(PY) r226report.py

round227:          ## round 227: following foreign investors into sectors -> results/round227/
	cd scripts/round3 && $(PY) r227.py download
	cd scripts/round3 && $(PY) r227.py check
	cd scripts/round3 && $(PY) r227report.py

round228:          ## round 228: following foreign investors into sectors, 2016 to 2020 -> results/round228/
	cd scripts/round3 && $(PY) r228.py check
	cd scripts/round3 && $(PY) r228.py fit
	cd scripts/round3 && $(PY) r228.py gross
	cd scripts/round3 && $(PY) r228report.py

round229:          ## round 229: three fit-year near misses held together -> results/round229/
	cd scripts/round3 && $(PY) r229.py fit
	cd scripts/round3 && $(PY) r229.py gross
	cd scripts/round3 && $(PY) r229.py test
	cd scripts/round3 && $(PY) r229report.py

round230:          ## round 230: timing the Nifty with foreign investors' bond buying -> results/round230/
	cd scripts/round3 && $(PY) r230.py check
	cd scripts/round3 && $(PY) r230.py fit
	cd scripts/round3 && $(PY) r230.py gross
	cd scripts/round3 && $(PY) r230report.py

round231:          ## round 231: Wikipedia views of Indian companies before Nifty moves -> results/round231/
	cd scripts/round3 && $(PY) r231.py check
	cd scripts/round3 && $(PY) r231.py fit
	cd scripts/round3 && $(PY) r231.py gross
	cd scripts/round3 && $(PY) r231report.py

round232:          ## round 232: the Nifty in results season -> results/round232/
	cd scripts/round3 && $(PY) r232.py check
	cd scripts/round3 && $(PY) r232.py fit
	cd scripts/round3 && $(PY) r232.py gross
	cd scripts/round3 && $(PY) r232report.py

round233:          ## round 233: Wikipedia views of the Indian market's own pages (not run) -> results/round233/
	cd scripts/round3 && $(PY) r233.py
	cd scripts/round3 && $(PY) r233report.py

round234:          ## round 234: Indian metal shares after copper moves -> results/round234/
	cd scripts/round3 && $(PY) r234.py check
	cd scripts/round3 && $(PY) r234.py fit
	cd scripts/round3 && $(PY) r234.py gross
	cd scripts/round3 && $(PY) r234report.py

round235:          ## round 235: the Nifty Next 50 against the Nifty after foreign selling -> results/round235/
	cd scripts/round3 && $(PY) r235.py check
	cd scripts/round3 && $(PY) r235.py fit
	cd scripts/round3 && $(PY) r235.py gross
	cd scripts/round3 && $(PY) r235report.py

round236:          ## round 236: midcaps against the Nifty after fear -> results/round236/
	cd scripts/round3 && $(PY) r236.py check
	cd scripts/round3 && $(PY) r236.py fit
	cd scripts/round3 && $(PY) r236.py gross
	cd scripts/round3 && $(PY) r236report.py

round237:          ## round 237: Indian IT shares after Nasdaq moves -> results/round237/
	cd scripts/round3 && $(PY) r237.py check
	cd scripts/round3 && $(PY) r237.py fit
	cd scripts/round3 && $(PY) r237.py gross
	cd scripts/round3 && $(PY) r237report.py

round238:          ## round 238: Indian pharma shares after the rupee weakens -> results/round238/
	cd scripts/round3 && $(PY) r238.py check
	cd scripts/round3 && $(PY) r238.py fit
	cd scripts/round3 && $(PY) r238.py gross
	cd scripts/round3 && $(PY) r238report.py

round239:          ## round 239: Indian auto shares after oil falls -> results/round239/
	cd scripts/round3 && $(PY) r239.py check
	cd scripts/round3 && $(PY) r239.py fit
	cd scripts/round3 && $(PY) r239.py gross
	cd scripts/round3 && $(PY) r239report.py

round240:          ## round 240: FMCG shares against the Nifty after fear -> results/round240/
	cd scripts/round3 && $(PY) r240.py check
	cd scripts/round3 && $(PY) r240.py fit
	cd scripts/round3 && $(PY) r240.py gross
	cd scripts/round3 && $(PY) r240report.py

round241:          ## round 241: buying stock futures after news of a dividend increase -> results/round241/
	cd scripts/round3 && $(PY) r241.py check
	cd scripts/round3 && $(PY) r241report.py

round242:          ## round 242: dividend increase news, held for six months or a year -> results/round242/
	cd scripts/round3 && $(PY) r242.py check
	cd scripts/round3 && $(PY) r242.py fit
	cd scripts/round3 && $(PY) r242.py gross
	cd scripts/round3 && $(PY) r242report.py

round243:          ## round 243: selling stock futures after news of an acquisition -> results/round243/
	cd scripts/round3 && $(PY) r243.py check
	cd scripts/round3 && $(PY) r243.py fit
	cd scripts/round3 && $(PY) r243.py gross
	cd scripts/round3 && $(PY) r243report.py

round244:          ## round 244: buying stock futures after news of a demerger -> results/round244/
	cd scripts/round3 && $(PY) r244.py check
	cd scripts/round3 && $(PY) r244.py fit
	cd scripts/round3 && $(PY) r244.py gross
	cd scripts/round3 && $(PY) r244report.py

round245:          ## round 245: selling stock futures after news of a default or insolvency -> results/round245/
	cd scripts/round3 && $(PY) r245.py check
	cd scripts/round3 && $(PY) r245.py fit
	cd scripts/round3 && $(PY) r245.py gross
	cd scripts/round3 && $(PY) r245report.py

round246:          ## round 246: buying stock futures after news of a stock split or bonus issue -> results/round246/
	cd scripts/round3 && $(PY) r246.py check
	cd scripts/round3 && $(PY) r246.py fit
	cd scripts/round3 && $(PY) r246.py gross
	cd scripts/round3 && $(PY) r246report.py

round247:          ## round 247: selling index straddles across RBI policy days -> results/round247/
	cd scripts/round3 && $(PY) r247.py check
	cd scripts/round3 && $(PY) r247.py fit
	cd scripts/round3 && $(PY) r247.py gross
	cd scripts/round3 && $(PY) r247report.py

round248:          ## round 248: selling stock straddles only outside results months -> results/round248/
	cd scripts/round3 && $(PY) r248.py check
	cd scripts/round3 && $(PY) r248.py fit
	cd scripts/round3 && $(PY) r248.py gross
	cd scripts/round3 && $(PY) r248report.py

round249:          ## round 249: selling index straddles across US Federal Reserve announcements -> results/round249/
	cd scripts/round3 && $(PY) r249.py download
	cd scripts/round3 && $(PY) r249.py check
	cd scripts/round3 && $(PY) r249.py fit
	cd scripts/round3 && $(PY) r249.py gross
	cd scripts/round3 && $(PY) r249report.py

round250:          ## round 250: liquid shares held only during the session, picked by a model trained on earlier years -> results/round250/
	cd scripts/round3 && $(PY) ohlc250.py build
	cd scripts/round3 && $(PY) r250.py table
	cd scripts/round3 && $(PY) r250.py check
	cd scripts/round3 && $(PY) r250.py fit
	cd scripts/round3 && $(PY) r250.py gross
	cd scripts/round3 && $(PY) r250.py test
	cd scripts/round3 && $(PY) r250checks.py

round251:          ## round 251: a weekly book of stock futures picked by a model trained on earlier years (data check fails) -> results/round251/
	cd scripts/round3 && $(PY) r251.py futures
	cd scripts/round3 && $(PY) r251.py check

round252:          ## round 252: round 251 with days that have no F&O file filled from the shares -> results/round252/
	cd scripts/round3 && $(PY) r252.py check
	cd scripts/round3 && $(PY) r252.py fit
	cd scripts/round3 && $(PY) r252.py gross

round253:          ## round 253: a monthly book of stock futures picked by a model trained on twelve years of shares -> results/round253/
	cd scripts/round3 && $(PY) r253.py check
	cd scripts/round3 && $(PY) r253.py fit
	cd scripts/round3 && $(PY) r253.py gross

round254:          ## round 254: switching to an ETF that trades cheap against its peers (data check fails) -> results/round254/
	cd scripts/round3 && $(PY) r254.py check

round255:          ## round 255: four retail breakout setups on the Nifty and Bank Nifty -> results/round255/
	cd scripts/round3 && $(PY) r255.py check
	cd scripts/round3 && $(PY) r255.py fit
	cd scripts/round3 && $(PY) r255.py gross
	cd scripts/round3 && $(PY) r255.py test

round256:          ## round 256: four retail swing-trading indicators on the Nifty future -> results/round256/
	cd scripts/round3 && $(PY) r256.py check
	cd scripts/round3 && $(PY) r256.py fit
	cd scripts/round3 && $(PY) r256.py gross

round257:          ## round 257: Connors RSI(2) and Supertrend on every stock future -> results/round257/
	cd scripts/round3 && $(PY) r257.py check
	cd scripts/round3 && $(PY) r257.py fit
	cd scripts/round3 && $(PY) r257.py gross

round258:          ## round 258: riding new listings after a strong first day (data check fails) -> results/round258/
	cd scripts/round3 && $(PY) r258.py events
	cd scripts/round3 && $(PY) r258.py check

round259:          ## round 259: open equals high and open equals low on stock futures -> results/round259/
	cd scripts/round3 && $(PY) r259.py check
	cd scripts/round3 && $(PY) r259.py fit
	cd scripts/round3 && $(PY) r259.py gross

round260:          ## round 260: Donchian breakouts and Bollinger Band reversals on every stock future -> results/round260/
	cd scripts/round3 && $(PY) r260.py check
	cd scripts/round3 && $(PY) r260.py fit
	cd scripts/round3 && $(PY) r260.py gross

round261:          ## round 261: four intraday setups on Nifty and Bank Nifty minute bars (needs MINUTE_SRC) -> results/round261/
	cd scripts/round3 && $(PY) minute261.py
	cd scripts/round3 && $(PY) r261.py check
	cd scripts/round3 && $(PY) r261.py fit
	cd scripts/round3 && $(PY) r261.py gross

round262:          ## round 262: the 9:20 short straddle on Nifty and Bank Nifty options (needs HF262, the Hugging Face minute data) -> results/round262/
	cd scripts/round3 && $(PY) r262.py check
	cd scripts/round3 && $(PY) r262.py fit
	cd scripts/round3 && $(PY) r262.py gross
	cd scripts/round3 && $(PY) r262.py test

round263:          ## round 263: hero-zero option buying on Nifty expiry afternoons (needs HF262) -> results/round263/
	cd scripts/round3 && $(PY) r263.py check
	cd scripts/round3 && $(PY) r263.py fit
	cd scripts/round3 && $(PY) r263.py gross

round264:          ## round 264: Nifty day trades on the morning put-call ratio (needs HF262) -> results/round264/
	cd scripts/round3 && $(PY) r264.py check
	cd scripts/round3 && $(PY) r264.py fit
	cd scripts/round3 && $(PY) r264.py gross

round265:          ## round 265: Nifty option skew and the next day (needs HF262) -> results/round265/
	cd scripts/round3 && $(PY) r265.py check && $(PY) r265.py fit

round266:          ## round 266: early option volume flow and the Nifty's rest of day (needs HF262) -> results/round266/
	cd scripts/round3 && $(PY) r266.py check && $(PY) r266.py fit

round267:          ## round 267 -> results/round267/ (see docs/round267_plan.md)
	cd scripts/round3 && $(PY) r267.py check && $(PY) r267.py fit

round268:          ## round 268 -> results/round268/ (see docs/round268_plan.md)
	cd scripts/round3 && $(PY) r268.py check && $(PY) r268.py fit

round269:          ## round 269 -> results/round269/ (see docs/round269_plan.md)
	cd scripts/round3 && $(PY) r269.py check && $(PY) r269.py fit

round270:          ## round 270 -> results/round270/ (see docs/round270_plan.md)
	cd scripts/round3 && $(PY) r270.py check && $(PY) r270.py fit

round271:          ## round 271 -> results/round271/ (see docs/round271_plan.md)
	cd scripts/round3 && $(PY) r271.py check && $(PY) r271.py fit

round272:          ## round 272 -> results/round272/ (see docs/round272_plan.md)
	cd scripts/round3 && $(PY) r272.py download && $(PY) r272.py events && $(PY) r272.py check && $(PY) r272.py fit

round273:          ## round 273 -> results/round273/ (see docs/round273_plan.md)
	cd scripts/round3 && $(PY) r273.py check && $(PY) r273.py fit

round274:          ## round 274 -> results/round274/ (see docs/round274_plan.md; needs make data-nsefo and make data-nsecm)
	cd scripts/round3 && $(PY) r274.py download && $(PY) r274.py check && $(PY) r274.py fit

round275:          ## round 275 -> results/round275/ (see docs/round275_plan.md; needs make data-nsecm; reads rbi.org.in)
	cd scripts/round3 && $(PY) r275.py rbi && $(PY) r275.py scan && $(PY) r275.py check && $(PY) r275.py fit && $(PY) r275.py gross && $(PY) r275.py test

crypto:            ## crypto rounds C1 to C22 on daily Bitcoin and Ether closes from Yahoo (C4 also needs make data-fomc) -> results/crypto/
	cd scripts/crypto && $(PY) -c "import c1; c1.download('BTC-USD'); c1.download('ETH-USD')"
	cd scripts/crypto && $(PY) c1.py fit && $(PY) c1.py test
	cd scripts/crypto && $(PY) c2.py fit && $(PY) c2.py test
	cd scripts/crypto && $(PY) c3.py fit && $(PY) c3.py test
	cd scripts/crypto && $(PY) c4.py fit && $(PY) c4.py test
	cd scripts/crypto && $(PY) c5.py fit
	cd scripts/crypto && $(PY) binance.py list && $(PY) binance.py fetch && $(PY) binance.py build
	cd scripts/crypto && $(PY) c6.py check && $(PY) c7.py check && $(PY) c8.py check && $(PY) c8.py fit
	cd scripts/crypto && $(PY) c9.py check && $(PY) c9.py fit
	cd scripts/crypto && $(PY) c10.py check && $(PY) c10.py fit && $(PY) c11.py check && $(PY) c11.py fit
	cd scripts/crypto && $(PY) binance_um.py list && $(PY) binance_um.py fetch && $(PY) binance_um.py build && $(PY) c13.py check && $(PY) c13.py fit && $(PY) c14.py check && $(PY) c14.py fit && $(PY) c15.py check && $(PY) c15.py fit && $(PY) c16.py check && $(PY) c16.py fit && $(PY) c16.py test && $(PY) c17.py check
	cd scripts/crypto && $(PY) c18.py download && $(PY) c18.py check && $(PY) c18.py fit
	cd scripts/crypto && $(PY) c19.py fetch && $(PY) c19.py build && $(PY) c19.py check && $(PY) c20.py check
	cd scripts/crypto && $(PY) c21.py fetch && $(PY) c21.py build && $(PY) c21.py check
	cd scripts/crypto && $(PY) c22.py check && $(PY) c22.py fit && $(PY) c22.py test

notebooks:
	$(PY) scripts/run_notebooks.py

clean:
	rm -rf $(BUILD) _skbuild *.egg-info
