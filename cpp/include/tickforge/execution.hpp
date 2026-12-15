#pragma once
// Execution against the replayed book, plus book snapshots for analysis.
#include <cstdint>
#include <vector>

#include "tickforge/types.hpp"

namespace tf {

#pragma pack(push, 1)
struct SliceFill {
  Timestamp ts;
  std::int64_t requested;
  std::int64_t filled;
  double avg_price;  // $ volume-weighted
  double mid;        // $ just before the slice
  double best;       // $ best contra price just before the slice
  std::int32_t levels;
  std::int32_t pad;
};
#pragma pack(pop)

// Replays `events` and, at each schedule time (non-decreasing), executes a
// marketable order of `qty[i]` shares on `side` (Sell = we sell into bids)
// against the book as it stands just before that time. Our orders do not
// persist in the book (temporary impact only; permanent impact is not modelled).
std::vector<SliceFill> run_schedule(const Event* events, std::size_t n, Side side, const Timestamp* times,
                                    const std::int64_t* qty, std::size_t m);

// Top-`levels` snapshots on a time grid: for each grid time, prices and sizes
// for bids then asks (row layout: [bid_px x L, bid_qty x L, ask_px x L, ask_qty x L]),
// computed from events strictly before that time.
std::vector<std::int64_t> book_snapshots(const Event* events, std::size_t n, const Timestamp* grid,
                                         std::size_t m, std::size_t levels);

}  // namespace tf
