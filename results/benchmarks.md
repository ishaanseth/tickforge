Machine: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 cores, c++ (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, Python 3.13.18. Medians of 3 repetitions.

| Benchmark | Time / iteration | Throughput |
|---|---:|---:|
| `BM_AddCancel/1000` | 105 ns | 19.37 M items/s |
| `BM_AddCancel/100000` | 332 ns | 6.08 M items/s |
| `BM_ExecuteFront` | 336 ns | 5.98 M items/s |
| `BM_MatchMarketOrder` | 650 ns | 6.16 M items/s |
| `BM_Replay/0` | 8.38 ms | 13.90 M items/s |
| `BM_Replay/1` | 12.36 ms | 9.49 M items/s |
| `BM_ItchDecode` | 4.17 ms | 72.44 M items/s, 2.07 GiB/s |
| `BM_HawkesLoglik/0` | 6.53 ms | 5.61 M items/s |
| `BM_HawkesLoglik/1` | 6.88 ms | 5.33 M items/s |
| `BM_HawkesSimulate` | 4.83 ms | 3.79 M items/s |

| Replay latency per message (tape on) | p50 | p90 | p99 | p99.9 | max |
|---|---:|---:|---:|---:|---:|
| synthetic(1800s, seed 42) (115,926 msgs) | 206 ns | 308 ns | 498 ns | 834 ns | 125.3 us |

- 6-d Hawkes log-likelihood on 7,425 events: C++ 1.31 ms vs NumPy 17 ms (13x), |difference| = 1.8e-12.
- `MatchingEngine.submit_limit` called from Python: 538 ns per call (includes building the fills list).
- `tickforge.replay` from Python with the full tape: 6.7 M events/s.
