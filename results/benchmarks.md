Machine: Intel(R) Xeon(R) Processor @ 2.30GHz, 4 cores, c++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, Python 3.13.18. Medians of 3 repetitions.

| Benchmark | Time / iteration | Throughput |
|---|---:|---:|
| `BM_AddCancel/1000` | 86 ns | 23.56 M items/s |
| `BM_AddCancel/100000` | 203 ns | 9.88 M items/s |
| `BM_ExecuteFront` | 300 ns | 6.71 M items/s |
| `BM_MatchMarketOrder` | 504 ns | 7.98 M items/s |
| `BM_Replay/0` | 7.40 ms | 15.76 M items/s |
| `BM_Replay/1` | 9.06 ms | 12.87 M items/s |
| `BM_ItchDecode` | 3.23 ms | 94.09 M items/s, 2.69 GiB/s |
| `BM_HawkesLoglik/0` | 5.39 ms | 6.80 M items/s |
| `BM_HawkesLoglik/1` | 5.84 ms | 6.28 M items/s |
| `BM_HawkesSimulate` | 4.06 ms | 4.50 M items/s |
| `BM_GridFeatures` | 18.21 ms | 6.44 M items/s |
| `BM_SumExpLoglik/0` | 0.72 ms | 8.79 M items/s |
| `BM_SumExpLoglik/1` | 0.82 ms | 7.66 M items/s |

| Replay latency per message (tape on) | p50 | p90 | p99 | p99.9 | max |
|---|---:|---:|---:|---:|---:|
| synthetic(1800s, seed 42) (115,926 msgs) | 136 ns | 247 ns | 431 ns | 560 ns | 46.0 us |
| 07302019_AAPL.tfev (1,315,842 msgs) | 228 ns | 371 ns | 1212 ns | 5361 ns | 291.3 us |
| 07302019_CSCO.tfev (541,311 msgs) | 227 ns | 393 ns | 2861 ns | 3336 ns | 727.6 us |
| 07302019_INTC.tfev (815,481 msgs) | 239 ns | 389 ns | 705 ns | 3069 ns | 386.0 us |
| 07302019_MSFT.tfev (1,211,420 msgs) | 225 ns | 353 ns | 726 ns | 2581 ns | 574.5 us |
| 08302019_AAPL.tfev (1,203,774 msgs) | 243 ns | 434 ns | 1360 ns | 6384 ns | 284.6 us |
| 08302019_CSCO.tfev (726,845 msgs) | 223 ns | 343 ns | 528 ns | 1474 ns | 105.3 us |
| 08302019_INTC.tfev (973,547 msgs) | 229 ns | 371 ns | 601 ns | 2756 ns | 854.3 us |
| 08302019_MSFT.tfev (1,560,585 msgs) | 246 ns | 378 ns | 601 ns | 3301 ns | 440.7 us |

- 6-d Hawkes log-likelihood on 7,425 events: C++ 1.06 ms vs NumPy 15 ms (14x), |difference| = 1.8e-12.
- `MatchingEngine.submit_limit` called from Python: 390 ns per call (includes building the fills list).
- `tickforge.replay` from Python with the full tape: 5.4 M events/s.
