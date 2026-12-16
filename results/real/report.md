### Replay audit

| Symbol, day | Messages | Visible executions | Hidden trades | Invariant violations | Shares conserved | Executions not at queue front |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| AAPL 30 Jul | 1,315,842 | 48,545 | 16,652 | 0 | yes | 359 (0.74%) |
| AAPL 30 Aug | 1,203,774 | 47,897 | 10,185 | 0 | yes | 87 (0.18%) |
| MSFT 30 Jul | 1,211,420 | 26,250 | 4,517 | 0 | yes | 50 (0.19%) |
| MSFT 30 Aug | 1,560,585 | 41,222 | 6,054 | 0 | yes | 134 (0.33%) |
| INTC 30 Jul | 815,481 | 19,947 | 2,909 | 0 | yes | 0 (0.00%) |
| INTC 30 Aug | 973,547 | 22,034 | 2,361 | 0 | yes | 122 (0.55%) |
| CSCO 30 Jul | 541,311 | 10,575 | 2,236 | 0 | yes | 24 (0.23%) |
| CSCO 30 Aug | 726,845 | 20,204 | 3,787 | 0 | yes | 25 (0.12%) |

### Order-flow imbalance: R² of 1 s mid changes

| Symbol | Level 1, 30 Jul (fit) | Integrated, 30 Jul (fit) | 10 levels, 30 Jul (fit) | Level 1, 30 Aug (held out) | Integrated, 30 Aug (held out) | 10 levels, 30 Aug (held out) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 0.64 | 0.85 | 0.86 | 0.41 | 0.69 | 0.68 |
| MSFT | 0.70 | 0.93 | 0.93 | 0.64 | 0.84 | 0.85 |
| INTC | 0.69 | 0.95 | 0.96 | 0.73 | 0.95 | 0.97 |
| CSCO | 0.68 | 0.95 | 0.98 | 0.63 | 0.91 | 0.92 |

### Micro-price: mean squared error relative to the mid, 30 Aug

| Symbol | Adjustment at top imbalance (ticks) | Mid changes scored | Weighted mid vs mid, next change | Micro-price vs mid, next change | Micro-price vs mid, 1 s ahead |
| --- | ---: | ---: | ---: | ---: | ---: |
| AAPL | +0.27 | 168,906 | +11.2% | -0.0% | +0.3% |
| MSFT | +0.44 | 195,606 | -1.1% | -3.4% | -1.9% |
| INTC | +0.53 | 197,854 | -5.1% | -4.9% | +31.9% |
| CSCO | +0.46 | 197,783 | -6.0% | -5.9% | +13.4% |

### Volatility, 30 Jul (annualised)

| Symbol | Mid changes | RV, every change | RV, 5 min | TSRV | Realised kernel |
| --- | ---: | ---: | ---: | ---: | ---: |
| AAPL | 51,057 | 9.4% | 12.1% | 11.2% | 11.0% |
| MSFT | 22,311 | 9.2% | 9.6% | 10.5% | 10.0% |
| INTC | 5,327 | 12.1% | 13.6% | 12.2% | 13.2% |
| CSCO | 3,094 | 8.5% | 7.8% | 7.8% | 9.6% |

### Order-sign memory, response and propagator, 30 Jul

| Symbol | Market orders | C(1) | ACF exponent γ | R(1) ticks | R(300) ticks | G(1) ticks | G(300) ticks | Max fit error (ticks) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 19,012 | 0.33 | 0.75 | 0.50 | 0.97 | 0.52 | 0.12 | 0.010 |
| MSFT | 10,334 | 0.37 | 0.36 | 0.46 | 1.05 | 0.47 | 0.20 | 0.015 |
| INTC | 5,636 | 0.49 | 0.26 | 0.28 | 1.26 | 0.27 | 0.16 | 0.037 |
| CSCO | 3,416 | 0.49 | 0.51 | 0.31 | 0.76 | 0.31 | 0.11 | 0.090 |

### Fill and cancel probability by queue position, 30 Jul

| Orders joining the best queue | Orders | 1 − KM at 10 s (biased) | Fill CIF at 10 s | Cancel CIF at 10 s |
| --- | ---: | ---: | ---: | ---: |
| AAPL, 0-100 sh ahead | 35,968 | 46% | 17% | 78% |
| AAPL, 100-200 sh ahead | 45,887 | 33% | 10% | 85% |
| AAPL, 200-348 sh ahead | 60,666 | 30% | 8% | 86% |
| AAPL, 348-17,092 sh ahead | 47,552 | 27% | 6% | 88% |
| INTC, 0-1,300 sh ahead | 40,203 | 22% | 8% | 80% |
| INTC, 1,300-2,282 sh ahead | 41,612 | 12% | 3% | 86% |
| INTC, 2,282-3,469 sh ahead | 40,905 | 9% | 2% | 88% |
| INTC, 3,469-33,863 sh ahead | 40,911 | 6% | 1% | 93% |

### Queue-reactive model vs data

| Symbol, day | θ | Moves/h, data | Moves/h, pooled refill | Moves/h, refill by role | Sign AC(1), data | pooled | by role |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| INTC 30 Jul | 0.68 | 253 | 107 | 106 | -0.05 | -0.04 | -0.27 |
| INTC 30 Aug | 0.75 | 295 | 135 | 136 | -0.13 | -0.01 | -0.32 |
| CSCO 30 Jul | 0.79 | 197 | 97 | 91 | -0.14 | -0.01 | -0.25 |
| CSCO 30 Aug | 0.73 | 341 | 163 | 153 | -0.10 | -0.02 | -0.26 |

### Hawkes kernels, 12:30-13:00 on 30 Jul

| Symbol | Events | KS, one exponential | KS, 6 exponentials | Branching, one exp. | Branching, 6 exp. | AIC improvement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 25,436 | 0.099 | 0.048 | 0.66 | 0.88 | 13,638 |
| MSFT | 35,337 | 0.155 | 0.101 | 0.65 | 0.88 | 23,280 |
| INTC | 23,767 | 0.144 | 0.085 | 0.66 | 0.87 | 16,198 |
| CSCO | 14,792 | 0.132 | 0.081 | 0.68 | 0.89 | 11,538 |

### Market making on the held-out day (30 Aug)

| Symbol, policy | P&L | Fills | Shares | P&L / 100 sh | Spread capture | Inventory | Rebates | 1 s markout (c/sh) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL, symmetric | −$2,238 | 5,227 | 344,697 | −$0.65 | $894 | −$3,816 | $689 | -0.68 |
| AAPL, GLFT | −$3,239 | 8,426 | 560,511 | −$0.58 | $1,144 | −$5,503 | $1,121 | -0.69 |
| AAPL, micro-price | −$3,388 | 8,652 | 580,031 | −$0.58 | $1,206 | −$5,753 | $1,160 | -0.72 |
| AAPL, micro-price, pull threatened side | −$2,909 | 6,669 | 452,668 | −$0.64 | $744 | −$4,551 | $905 | -0.76 |
| MSFT, symmetric | −$872 | 1,702 | 140,328 | −$0.62 | $317 | −$1,468 | $281 | -0.39 |
| MSFT, GLFT | −$1,890 | 9,144 | 735,000 | −$0.26 | $1,433 | −$4,792 | $1,470 | -0.45 |
| MSFT, micro-price | −$1,265 | 7,386 | 603,333 | −$0.21 | $1,146 | −$3,616 | $1,207 | -0.45 |
| MSFT, micro-price, pull threatened side | −$289 | 4,276 | 357,299 | −$0.08 | $483 | −$1,483 | $715 | -0.48 |
| INTC, symmetric | −$132 | 52 | 4,334 | −$3.05 | $19 | −$157 | $9 | -0.70 |
| INTC, GLFT | −$515 | 2,832 | 197,414 | −$0.26 | $698 | −$1,607 | $395 | -0.39 |
| INTC, micro-price | −$790 | 1,645 | 120,887 | −$0.65 | $409 | −$1,434 | $242 | -0.42 |
| INTC, micro-price, pull threatened side | −$407 | 370 | 28,868 | −$1.41 | $86 | −$543 | $58 | -0.43 |
| CSCO, symmetric | −$249 | 50 | 4,700 | −$5.30 | $19 | −$271 | $9 | -0.35 |
| CSCO, GLFT | −$389 | 2,779 | 233,762 | −$0.17 | $805 | −$1,660 | $468 | -0.35 |
| CSCO, micro-price | −$220 | 2,200 | 188,325 | −$0.12 | $658 | −$1,253 | $377 | -0.35 |
| CSCO, micro-price, pull threatened side | −$71 | 1,503 | 131,701 | −$0.05 | $447 | −$773 | $263 | -0.35 |

### Transient-impact execution, 30 Jul (cost in bps)

| Symbol | Order (sh) | Exp. decay time | Power-law exponent | TWAP, power-law world | Exp.-optimal, power-law world | Power-optimal, power-law world | Exp.-optimal, exp. world |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 12,593 | 257 s | 0.34 | 3.90 | 4.17 | 3.86 | 2.13 |
| MSFT | 7,537 | 709 s | 0.22 | 4.64 | 5.22 | 4.58 | 3.39 |
| INTC | 8,649 | 1859 s | 0.16 | 5.54 | 6.47 | 5.47 | 4.89 |
| CSCO | 4,231 | 2132 s | 0.25 | 2.98 | 3.88 | 2.93 | 2.71 |

### Mid-move forecasting, trained 30 Jul, tested 30 Aug

| Model | AAPL log-loss gain | AAPL macro F1 | MSFT log-loss gain | MSFT macro F1 | INTC log-loss gain | INTC macro F1 | CSCO log-loss gain | CSCO macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| class prior | — | 0.20 | — | 0.13 | — | 0.28 | — | 0.27 |
| logistic, L1 imbalance | -0.2% | 0.30 | +0.4% | 0.36 | +5.1% | 0.28 | +4.1% | 0.27 |
| logistic, all features | +0.0% | 0.30 | +3.5% | 0.42 | +8.1% | 0.31 | +9.7% | 0.36 |
| gradient boosting | -3.8% | 0.32 | -0.1% | 0.40 | -1.6% | 0.38 | -2.6% | 0.39 |
| MLP (64-64) | -34.1% | 0.34 | -52.4% | 0.37 | -117.8% | 0.38 | -157.5% | 0.40 |
| DeepLOB-style CNN-LSTM | +0.8% | 0.20 | +3.3% | 0.33 | +1.2% | 0.29 | +1.8% | 0.30 |
