#pragma once
// Rebuilds the L3 book from a normalised event stream and audits it.
//
// Every event is resolved against the book before it is applied (side, price,
// remaining size, queue priority), which yields an analysis-ready "tape" and
// lets the replayer check exchange invariants message by message.
#include <algorithm>
#include <cstdint>
#include <vector>

#include "tickforge/order_book.hpp"
#include "tickforge/types.hpp"

namespace tf {

// Regular session in ns since midnight (Eastern time, as in ITCH timestamps).
inline constexpr Timestamp kOpenNs = 9LL * 3600 * 1'000'000'000 + 30LL * 60 * 1'000'000'000;
inline constexpr Timestamp kCloseNs = 16LL * 3600 * 1'000'000'000;

namespace tape_flags {
inline constexpr std::uint8_t kAtBest = 1;      // touched order was at the best price of its side
inline constexpr std::uint8_t kAtFront = 2;     // touched order was first in its queue
inline constexpr std::uint8_t kUnknownRef = 4;  // event referenced an id not in the book
inline constexpr std::uint8_t kRegular = 8;     // inside 09:30-16:00
inline constexpr std::uint8_t kCrossedAfter = 16;
inline constexpr std::uint8_t kReplaceOut = 32;  // removal half of a cancel-replace
inline constexpr std::uint8_t kReplaceIn = 64;   // insertion half of a cancel-replace
}  // namespace tape_flags

#pragma pack(push, 1)
struct TapeRow {
  Timestamp ts;
  OrderId id;
  std::int64_t price;     // resolved price of the touched order (or trade price)
  std::int64_t qty;       // shares added/executed/cancelled
  std::int64_t bid;       // best bid after the event (0 if empty)
  std::int64_t ask;       // best ask after the event (0 if empty)
  std::int64_t bid_size;  // shares at best bid after the event
  std::int64_t ask_size;  // shares at best ask after the event
  std::int64_t level_before;  // shares at the touched price level before the event
  std::int64_t ahead;         // shares ahead of the touched order before the event
  std::uint64_t seq;          // arrival priority of the touched order
  std::uint8_t type;
  std::uint8_t side;
  std::uint8_t flags;
  std::uint8_t pad[5];
};
#pragma pack(pop)
static_assert(sizeof(TapeRow) == 96);

struct ReplayStats {
  std::uint64_t events = 0;
  std::uint64_t adds = 0;
  std::uint64_t executes = 0;
  std::uint64_t executes_with_price = 0;
  std::uint64_t cancels = 0;
  std::uint64_t deletes = 0;
  std::uint64_t replaces = 0;
  std::uint64_t hidden_trades = 0;
  std::uint64_t cross_trades = 0;
  std::uint64_t unknown_refs = 0;
  std::uint64_t duplicate_adds = 0;
  std::uint64_t over_executions = 0;        // executed more than the order had
  std::uint64_t over_cancels = 0;           // cancelled more than the order had
  std::uint64_t regular_executes = 0;
  std::uint64_t exec_not_at_best = 0;       // regular-session E not at best price (invariant: 0)
  std::uint64_t exec_not_at_front = 0;      // regular-session E not first in queue
  std::uint64_t crossed_events_regular = 0; // regular-session events leaving the book crossed
  std::uint64_t non_monotonic_ts = 0;
  std::int64_t shares_added = 0;
  std::int64_t shares_executed = 0;
  std::int64_t shares_cancelled = 0;  // includes deletes and the removal half of replaces
};

// Initial order capacity for replaying `n_events` events. Resting orders are a
// small fraction of the stream; the pool and id map grow if this is too small,
// and over-reserving costs a large up-front allocation on short streams.
inline std::size_t reserve_for(std::size_t n_events) noexcept {
  return std::clamp<std::size_t>(n_events / 8, std::size_t{1} << 12, std::size_t{1} << 22);
}

class Replayer {
 public:
  explicit Replayer(std::size_t reserve_orders = 1 << 20) : book_(reserve_orders) {}

  // Applies one event; appends 0-2 tape rows to `tape` if non-null.
  void apply(const Event& e, std::vector<TapeRow>* tape = nullptr);
  void apply_all(const Event* events, std::size_t n, std::vector<TapeRow>* tape = nullptr) {
    for (std::size_t i = 0; i < n; ++i) apply(events[i], tape);
  }

  [[nodiscard]] const OrderBook& book() const noexcept { return book_; }
  [[nodiscard]] const ReplayStats& stats() const noexcept { return stats_; }
  // Conservation: added == resting + executed + cancelled (in shares).
  [[nodiscard]] bool conserved() const noexcept {
    return stats_.shares_added ==
           book_.total_qty(Side::Buy) + book_.total_qty(Side::Sell) + stats_.shares_executed +
               stats_.shares_cancelled;
  }

 private:
  TapeRow make_row(const Event& e) const;
  void finish_row(TapeRow& r) const;
  OrderBook book_;
  ReplayStats stats_;
  Timestamp last_ts_ = 0;
};

}  // namespace tf
