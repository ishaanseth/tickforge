#pragma once
// Continuous price-time priority matching on top of OrderBook.
#include <vector>

#include "tickforge/order_book.hpp"

namespace tf {

struct Fill {
  OrderId taker;
  OrderId maker;
  Side taker_side;
  Price price;  // always the resting (maker) order's price
  Qty qty;
};

class MatchingEngine {
 public:
  explicit MatchingEngine(std::size_t reserve_orders = 1 << 16) : book_(reserve_orders) {}

  // Matches an incoming limit order against the opposite side while it
  // crosses, then rests any remainder. Fills are appended to `fills`.
  // Returns shares rested (0 if fully filled or rejected).
  Qty submit_limit(OrderId id, Side side, Price price, Qty qty, std::vector<Fill>& fills);
  // Immediate-or-cancel market order. Returns shares filled.
  Qty submit_market(OrderId id, Side side, Qty qty, std::vector<Fill>& fills);
  Qty cancel(OrderId id, Qty qty) { return book_.cancel(id, qty); }
  Qty remove(OrderId id) { return book_.remove(id); }

  [[nodiscard]] const OrderBook& book() const noexcept { return book_; }
  [[nodiscard]] OrderBook& book() noexcept { return book_; }

 private:
  Qty match(OrderId id, Side side, Price limit, bool has_limit, Qty qty, std::vector<Fill>& fills);
  OrderBook book_;
};

}  // namespace tf
