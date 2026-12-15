# tickforge

**A C++20 limit-order-book engine for market microstructure research: L3 replay of Nasdaq TotalView-ITCH 5.0, multivariate Hawkes order-flow models, and queue-aware market-making and execution backtests, with Python bindings.**

tickforge rebuilds the full order book from every message, checks it against exchange invariants, models how order flow excites itself, and tests quoting and execution policies against the replayed queue. The question it answers is not "did a signal go up" but "if I had been resting in this queue with this latency, would I have been filled, and what did that fill cost me".

Every number and figure below was produced by the scripts in this repo on the machine named in [Benchmarks](#benchmarks). Figures labelled *simulated* come from the documented Hawkes-driven generator; the same scripts run unchanged on real ITCH data after `make data` (see [Data](#data)).

```
make build      # C++ library, tools, tests, benchmarks, Python package (editable)
make test       # GoogleTest (36 tests) + pytest (35 tests; 4 need real data)
make data       # one command: download the Nasdaq ITCH 5.0 sample, verify md5, extract symbols
make bench      # results/benchmarks.{json,md}
make figures    # docs/figures/*.png and results/<source>.json
make notebooks  # execute notebooks/*.ipynb in place
```

---

## Contents

- [Architecture](#architecture)
- [What is modelled](#what-is-modelled)
- [Results on the simulated market](#results-on-the-simulated-market)
- [Benchmarks](#benchmarks)
- [Correctness: invariants and tests](#correctness-invariants-and-tests)
- [Data](#data)
- [Notebooks](#notebooks)
- [Limitations](#limitations)
- [Layout](#layout)

---

## Architecture

```
             Nasdaq TotalView-ITCH 5.0 (.gz)              Hawkes generator (documented, seeded)
                         |                                            |
             itch.cpp  zlib stream, big-endian,             synthetic.cpp  Ogata thinning drives a
             length-framed decode, symbol filter            real MatchingEngine (6 event types)
                         |                                            |
                         +---------------> Event stream <-------------+
                                  48-byte records (.tfev)
                                           |
                                  replay.cpp  Replayer
                     OrderBook (price-time FIFO per level, std::map of levels,
                     open-addressing id map)  +  invariant audit  +  96-byte tape
                     (queue ahead, level depth, best prices, flags per message)
                                           |
          +--------------------+-----------+-----------+----------------------+
          |                    |                       |                      |
   hawkes.cpp           backtest.cpp            execution.cpp           bindings/module.cpp
   O(N D^2) likelihood  virtual orders in the   schedules walk the      pybind11, GIL released,
   + exact gradient,    real queue: latency,    replayed depth          records as NumPy
   Ogata simulation,    post-only, fees,                                structured arrays
   compensator          rebates, liquidation                                   |
          |                    |                       |                      |
          +--------------------+-----------+-----------+----------------------+
                                           |
                          python/tickforge   (typed, mypy --strict)
          hawkes.fit (L-BFGS-B MLE)   quoting.GLFTExact   execution.ACModel
          analysis: A/k calibration, realized vol, P&L attribution, markouts, queue fill curves
          data: one-command ITCH fetch + extract
```

The hot path (decode, book updates, replay, likelihood, simulation, backtest) is C++20 compiled with `-O3`, `-Wall -Wextra -Wconversion -Werror` in CI, and run under ASan/UBSan in a separate CI job. Python orchestrates: fitting, calibration, analysis and plots. C++ records cross into Python as NumPy structured arrays (inputs are read in place, outputs copied once), and their dtypes are checked against the C++ layouts in a test.

---

## What is modelled

### 1. The book

Each price level is an intrusive FIFO of orders; levels live in an ordered map per side; order ids resolve through an open-addressing hash map. Adds, executions, cancels, deletes and replaces are applied exactly as ITCH specifies (a replace loses time priority). For each message the replayer records, among other things, the visible shares **ahead** of the touched order in its queue, which is what the backtests and the queue study use.

### 2. Order flow as a multivariate Hawkes process

Events at the touch are reduced to six marks: market buy, market sell, limit bid, limit ask, cancel bid, cancel ask. Their intensities are

$$
\lambda_i(t) = \mu_i + \sum_{j=1}^{D} \sum_{t^j_k < t} \alpha_{ij}\, e^{-\beta_{ij}(t - t^j_k)}
$$

with log-likelihood on $[0, T]$

$$
\log L = \sum_{i}\Big(\sum_{k} \log \lambda_i(t^i_k) - \mu_i T - \sum_j \frac{\alpha_{ij}}{\beta_{ij}} \sum_{t^j_k \le T} \big(1 - e^{-\beta_{ij}(T - t^j_k)}\big)\Big).
$$

The excitation sums are carried forward with the Ozaki recursion $R_{ij}(k) = e^{-\beta_{ij}\Delta t}\,(R_{ij}(k-1) + \mathbb{1}[\text{mark}_{k-1} = j])$, so the likelihood and its exact gradient cost $O(ND^2)$ rather than $O(N^2)$. Fitting maximises over log-parameters with L-BFGS-B; the decay can be shared, per target, or a full matrix. The process is stationary when the spectral radius of $\alpha/\beta$ is below 1, and that radius (the branching ratio) is the fraction of events triggered by earlier events. Goodness of fit uses the time-rescaling theorem: compensator increments $\Lambda_i(t^i_k) - \Lambda_i(t^i_{k-1})$ are i.i.d. Exp(1) under the true model, tested with Kolmogorov-Smirnov.

### 3. Market making

**Fill intensity.** A quote at distance $\delta$ from the mid is hit at rate $\lambda(\delta) = A e^{-k\delta}$; $A$ and $k$ are fitted from how deep each market order (a same-timestamp sweep) reached relative to the pre-trade mid.

**Avellaneda-Stoikov** reservation price and spread:

$$
r = s - q\gamma\sigma^2\tau, \qquad \delta^a + \delta^b = \gamma\sigma^2\tau + \tfrac{2}{\gamma}\ln\!\big(1 + \tfrac{\gamma}{k}\big).
$$

**Guéant-Lehalle-Fernandez-Tapia (GLFT)** with inventory bounded by $|q| \le Q$. With $\eta = A(1+\gamma/k)^{-(1+k/\gamma)}$ the value function reduces to the linear system $\partial_t v = M v$, $M$ tridiagonal with diagonal $\tfrac{k}{2}\gamma\sigma^2 q^2$ and off-diagonals $-\eta$, so $v(\tau) = e^{-M\tau}\mathbf{1}$ and

$$
\delta^b_q = \frac1k \ln\frac{v_q}{v_{q+1}} + \frac1\gamma\ln\!\Big(1+\frac\gamma k\Big), \qquad
\delta^a_q = \frac1k \ln\frac{v_q}{v_{q-1}} + \frac1\gamma\ln\!\Big(1+\frac\gamma k\Big).
$$

`GLFTExact` solves this with a symmetric eigendecomposition rescaled by $e^{w_{\min}\tau}$ (plain `expm` underflows for long horizons); the stationary quotes come from the eigenvector of the smallest eigenvalue. The C++ backtest uses the closed-form asymptotic approximation

$$
\delta^{b,a}_q \approx \frac1\gamma\ln\!\Big(1+\frac\gamma k\Big) \pm \Big(q \pm \tfrac12\Big)\sqrt{\frac{\sigma^2\gamma}{2kA}\Big(1+\frac\gamma k\Big)^{1+k/\gamma}}.
$$

**The backtest.** Quotes are recomputed every 100 ms from information strictly before the decision time, sent with a fixed latency (100 µs by default), rounded away from the mid to the tick and clamped to be post-only. A resting virtual order joins behind every order already at its price; because the data is L3 and the ids ahead of us are known, it fills only after those shares have traded, and a cancel moves it forward only if that order was ahead. Fills earn a maker rebate; the position is liquidated with a taker order (paying the fee and walking the book) at the end. P&L is decomposed into spread capture, inventory revaluation, rebates and liquidation cost, and the identity is tested.

### 4. Optimal execution (Almgren-Chriss)

Selling $X$ shares over $T$ with temporary impact $h(v) = \epsilon\,\mathrm{sgn}(v) + \eta v$:

$$
x(t) = X\,\frac{\sinh(\kappa(T-t))}{\sinh(\kappa T)}, \qquad \kappa = \sqrt{\lambda\sigma^2/\eta},
$$

with the discrete-time expected cost and variance giving the efficient frontier. $\eta$ is fitted by walking the replayed book with market orders of increasing size, and each schedule (rounded to 100-share lots without changing the total) is then executed against the replayed depth from many start times.

---

## Results on the simulated market

Source: `python scripts/make_figures.py` on one simulated hour (seed 2026, 231,740 messages); every number below is in [`results/synthetic.json`](results/synthetic.json). The generator is the 6-d Hawkes process in [`flow.py`](python/tickforge/flow.py) (branching ratio 0.35) placing orders on a real `MatchingEngine`. It is a test bed, not a claim about any market; the real-data run is `python scripts/make_figures.py --source real --symbol AAPL` after `make data`.

**The book.** The replay audit finds zero invariant violations and conserves shares (21,233,600 added = 5,559,400 executed + 15,670,300 cancelled).

![Resting depth by price level, simulated](docs/figures/synthetic_book.png)

**Hawkes fit.** 221,274 events at the touch, fitted in about 10 s with a shared decay. The recovered branching matrix is within 0.038 of the truth in every entry, $\hat\beta = 20.8$/s against a true 20, and the branching ratio is 0.353 against 0.35. Time rescaling accepts the Hawkes model (KS statistic 0.0021, p = 0.29) and decisively rejects a Poisson model with the same mean rates (KS 0.067, p-value 0 to double precision). AIC improves by 18,519.

![True vs fitted branching matrix and time-rescaling QQ plot, simulated](docs/figures/synthetic_hawkes.png)

**Quotes.** Calibration gives $\sigma = 0.0076$ USD/√s, $A = 4.42$/s and $k = 154$ per USD from 33,387 market orders. With $\gamma = 0.5$ the exact GLFT half-spread at zero inventory is 0.66 cents, and the closed form is within 0.87% of the exact solution for $|q| \le 3$ lots. It diverges near the inventory limit, where the exact solution quotes much more aggressively on the side that reduces inventory.

![Exact GLFT quotes vs closed form, simulated](docs/figures/synthetic_glft.png)

**Market making.** One hour, 100-share lots, at most 10 lots of inventory, 100 µs latency, 0.20 c/share rebate, 0.30 c/share taker fee:

| Policy | P&L | Fills | Shares | Spread capture | Inventory | Rebates | Liquidation | Max \|inventory\| |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Symmetric, 1 tick | $321.3 | 1,001 | 100,100 | $838.0 | −$714.5 | $200.2 | −$2.4 | 1,000 |
| Avellaneda-Stoikov | $325.2 | 336 | 33,600 | $243.0 | $15.0 | $67.2 | $0.0 | 400 |
| GLFT | $667.1 | 1,367 | 136,700 | $1,033.0 | −$638.5 | $273.4 | −$0.8 | 1,000 |

![P&L paths and markouts, simulated](docs/figures/synthetic_backtest.png)

> **Read this table as a test of the machinery, not as evidence of an edge.** Markouts stay positive at every horizon from 0 to 60 s (0.53 to 0.86 cents/share): the simulator has no informed traders, so passive fills are not adversely selected. On a real venue the same markout curve is the first thing to check, and it typically turns negative within seconds. The large negative inventory P&L for the two policies that hit the inventory limit comes from the simulated mid trending (its 600 s variance is about 2.7 times what 1-second volatility implies; notebook 02 measures this).

**Execution.** Selling 20,000 shares over 600 s in 20 slices from 50 start times. Book-walk calibration gives $\eta = 6.1\times10^{-5}$ and $\epsilon = 0.53$ c/share. The figure plots shortfall minus TWAP on the same start times, against the model's expected difference:

| Risk aversion $\lambda$ | Replayed − TWAP (c/share) | 95% CI half-width | Model E[cost] − TWAP |
|---|---:|---:|---:|
| 1e−6 | −0.09 | 0.13 | +0.0005 |
| 3e−6 | −0.19 | 0.34 | +0.004 |
| 1e−5 | −0.54 | 0.95 | +0.030 |
| 3e−5 | −0.92 | 1.87 | +0.128 |

No difference is statistically distinguishable from zero. The model's predicted cost premium for front-loading is tiny next to the price risk, and the replay has only temporary impact: the virtual book refills between slices.

![Almgren-Chriss frontier and replayed shortfall, simulated](docs/figures/synthetic_execution.png)

**Queue position.** Of limit orders arriving at the best price, 63% of those with 1-199 shares ahead trade before leaving the book, against 25% with 8,000-15,999 ahead. Orders that open a new level (0 ahead) fill less often (58%) than those that join one with a short queue.

![Fill probability vs queue position, simulated](docs/figures/synthetic_queue.png)

---

## Benchmarks

`python scripts/run_benchmarks.py` on an Intel Xeon @ 2.10 GHz, 4 cores, g++ 13.3, `-O3`, Python 3.13. Google Benchmark, median of 3 repetitions of at least 1 s each; an item is one message or one event. Copied from [`results/benchmarks.md`](results/benchmarks.md):

| Benchmark | Time / iteration | Throughput |
|---|---:|---:|
| `BM_AddCancel/1000` (add + cancel, 1,000 live orders) | 105 ns | 19.37 M items/s |
| `BM_AddCancel/100000` (add + cancel, 100,000 live orders) | 332 ns | 6.08 M items/s |
| `BM_ExecuteFront` | 336 ns | 5.98 M items/s |
| `BM_MatchMarketOrder` | 650 ns | 6.16 M items/s |
| `BM_Replay/0` (book only) | 8.38 ms | 13.90 M items/s |
| `BM_Replay/1` (book + 96-byte tape) | 12.36 ms | 9.49 M items/s |
| `BM_ItchDecode` | 4.17 ms | 72.44 M items/s, 2.07 GiB/s |
| `BM_HawkesLoglik/0` (value) | 6.53 ms | 5.61 M items/s |
| `BM_HawkesLoglik/1` (value + gradient) | 6.88 ms | 5.33 M items/s |
| `BM_HawkesSimulate` | 4.83 ms | 3.79 M items/s |

Per-message `apply()` latency, measured with `steady_clock` around each message (tape on):

| Stream | p50 | p90 | p99 | p99.9 | max |
|---|---:|---:|---:|---:|---:|
| simulated, 1,800 s, seed 42 (115,926 msgs) | 206 ns | 308 ns | 498 ns | 834 ns | 125.3 µs |

- 6-d Hawkes log-likelihood on 7,425 events: C++ 1.31 ms against a vectorised NumPy implementation at 17 ms (13×), agreeing to 1.8e−12.
- `MatchingEngine.submit_limit` called from Python: 538 ns per call, including building the fills list.
- `tickforge.replay` from Python with the full tape: 6.7 M events/s.

Notes: the latency numbers include the clock read itself, and the max is a single outlier (page faults and scheduling on a shared VM). Google Benchmark prints "Library was built as DEBUG"; that refers to the distribution's prebuilt `libbenchmark`, not to tickforge, which is built in Release. Real-ITCH latency rows are added automatically when `data/*.tfev` exists.

---

## Correctness: invariants and tests

**C++ (GoogleTest, 36 tests)**, run in CI on gcc 13, clang 18, AppleClang (GitHub's latest macOS runner) and under ASan + UBSan:

- **Differential tests.** 20 random seeds of add/execute/cancel/replace sequences against a naive vector-based book; 30 seeds of random limit and market orders against a linear-scan reference matching engine, checking every fill and the conservation identity *submitted = resting + 2·traded + cancelled*.
- **ITCH.** Message lengths against the specification, big-endian field decoding, encode/decode round trips for every message type, truncated input rejected, and a 60,000-message gzip file with symbol filtering.
- **Replay invariants.** Queue position resolved on the tape, replace emitted as out/in, anomalies counted rather than hidden, and a simulated stream that must be fully clean (no unknown ids, over-executions, executions away from the best price or the front of the queue, crossed books or timestamps going backwards).
- **Hawkes.** Ozaki recursion against the $O(N^2)$ brute-force likelihood, gradient against finite differences, simulated mean rate against $(I - \alpha/\beta)^{-1}\mu$, compensator increments passing KS against Exp(1) while a Poisson model is rejected, determinism under a seed.
- **Backtest.** A virtual order cannot fill until the queue ahead has traded; latency delays activation; **no look-ahead**: splicing a different future onto the stream after time $t$ leaves every decision and fill before $t$ unchanged; the accounting identity holds and inventory stays within its limit (plus one lot for orders already in flight).
- **Quoting.** Avellaneda-Stoikov spread formula and skew, GLFT symmetry and its risk-neutral limit.

**Python (pytest, 35 tests)**, on Python 3.10, 3.12 and 3.13: dtype layout against the C++ structs, maximum-likelihood recovery of known parameters in 1, 2 and 3 dimensions, the time-rescaling test, a Monte Carlo check that the mean count error shrinks like $1/\sqrt{n}$, the 6-d fit on a replayed tape, exact GLFT against the closed form and the finite-horizon solution converging to the stationary one, Almgren-Chriss (zero risk aversion is TWAP, the frontier trades cost for variance, integer rounding keeps the total), no look-ahead through the Python API, and P&L attribution summing to the reported P&L. Four tests run invariant audits on real AAPL, MSFT, INTC and CSCO streams and are skipped until `make data` has run.

Static checks: `ruff` (lint and format) and `mypy --strict` over the package, tests and scripts.

---

## Data

**Real data: Nasdaq TotalView-ITCH 5.0.** Nasdaq publishes full-day sample files at `https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/`. `make data` (or `python -m tickforge.data all --date 07302019 --symbols AAPL MSFT INTC CSCO`) downloads the 30 Jul 2019 file with resume support, verifies its MD5 against Nasdaq's published checksum, and extracts the chosen symbols to `data/<date>_<SYMBOL>.tfev` with `tf_extract`. The download is about 3.7 GB. Raw data and extracted files are never committed (`.gitignore`); only derived figures and statistics are.

**Simulated data.** `SyntheticMarket` draws event times from the 6-d Hawkes process by Ogata thinning and turns each event into an order on a real `MatchingEngine`: limit orders improve the touch with probability 0.4 or join at a geometric depth, market orders have geometric size and sweep the book, cancels pick a resting order near the touch. All parameters are in `flow.py` and `core.py` and mirrored in `cpp/tests/test_helpers.hpp`; a seed fully determines the stream.

**Why not LOBSTER.** LOBSTER's free sample files are no longer offered, and its academic trial terms forbid publishing results derived from the data, which a public repo with figures would do. ITCH covers the same ground at the message level.

---

## Notebooks

Both are executed in place by `make notebooks`, so the committed outputs are real. They use ITCH data when present and the simulated market otherwise, and say which at the top.

- [`01_order_flow.ipynb`](notebooks/01_order_flow.ipynb): replay audit, the 6-d Hawkes fit and its time-rescaling test, window-by-window stability, and two failure modes: forcing one decay rate onto flow with two time scales (KS p-value 3.6e−44 on the slow dimension, fixed by a full decay matrix), and coarse timestamps (estimates hold to 1 ms but collapse at 10 ms for a 5 ms kernel).
- [`02_quoting_and_execution.ipynb`](notebooks/02_quoting_and_execution.ipynb): A/k and volatility calibration, exact vs closed-form GLFT, the three-policy backtest with attribution, and the stress tests: latency from 0 to 50 ms, markouts, sensitivity to the uncalibrated risk aversion, Almgren-Chriss replayed from 49 start times, and the variance-ratio check that explains why the simulator flatters market making.

---

## Limitations

- **No feedback from our orders.** Virtual orders never change the replayed flow: fills, queue position and impact are computed against a market that does not know we exist. This is standard for L3 replay and is optimistic for large sizes or aggressive quoting.
- **Temporary impact only in execution.** The book refills between slices, so the benefit of trading slowly is understated and permanent impact is absent.
- **Hidden liquidity.** Non-displayed orders and midpoint executions appear in ITCH only as trades; they are counted in the audit but not modelled in queue position.
- **Exponential kernels.** Empirical order flow shows slower, power-law-like decay; a full decay matrix helps (notebook 01) but is still an approximation.
- **Uncalibrated preferences.** Risk aversion ($\gamma$, $\lambda$) is a choice, and notebook 02 shows how much results move with it.
- **Flat fees.** One maker rebate and one taker fee per share; tiered schedules are not modelled.
- **Simulated results are a test bed.** The generator has no informed flow, so its market-making P&L is not evidence that any policy works on a real venue.
- **Single venue.** Nasdaq's book only; no consolidated NBBO, other exchanges or dark pools.

---

## Layout

```
cpp/include/tickforge/   types, flat_id_map, order_book, matching_engine, itch, event_io,
                         replay, hawkes, synthetic, quoting, backtest, execution
cpp/src/                 implementations
cpp/tools/               tf_extract (ITCH -> .tfev per symbol), tf_replay (audit as JSON)
cpp/tests/               GoogleTest suites
cpp/bench/               bench_core (Google Benchmark), latency (per-message percentiles)
bindings/module.cpp      pybind11 module tickforge._core
python/tickforge/        typed Python API (py.typed, _core.pyi stubs)
tests/                   pytest
scripts/                 run_benchmarks.py, make_figures.py, run_notebooks.py
notebooks/               executed notebooks
results/, docs/figures/  generated outputs
```

Build requirements: CMake ≥ 3.24, a C++20 compiler, zlib, GoogleTest and Google Benchmark (system packages, or fetched by CMake if absent), Python ≥ 3.10 with NumPy and SciPy. `pip install ".[dev]"` builds the extension with scikit-build-core.

## References

- Almgren, R. and Chriss, N. (2001). Optimal execution of portfolio transactions. *Journal of Risk*.
- Avellaneda, M. and Stoikov, S. (2008). High-frequency trading in a limit order book. *Quantitative Finance*.
- Guéant, O., Lehalle, C.-A. and Fernandez-Tapia, J. (2013). Dealing with the inventory risk: a solution to the market making problem. *Mathematics and Financial Economics*.
- Hawkes, A. G. (1971). Spectra of some self-exciting and mutually exciting point processes. *Biometrika*.
- Ogata, Y. (1981). On Lewis' simulation method for point processes. *IEEE Transactions on Information Theory*.
- Ozaki, T. (1979). Maximum likelihood estimation of Hawkes' self-exciting point processes. *Annals of the Institute of Statistical Mathematics*.
- Bacry, E., Mastromatteo, I. and Muzy, J.-F. (2015). Hawkes processes in finance. *Market Microstructure and Liquidity*.
- Nasdaq TotalView-ITCH 5.0 specification.

## License

MIT
