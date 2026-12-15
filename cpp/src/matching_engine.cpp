#include "tickforge/matching_engine.hpp"

#include <algorithm>

namespace tf {

Qty MatchingEngine::match(OrderId id, Side side, Price limit, bool has_limit, Qty qty,
                          std::vector<Fill>& fills) {
  const Side contra = opposite(side);
  Qty remaining = qty;
  while (remaining > 0) {
    const auto best = book_.best(contra);
    if (!best) break;
    if (has_limit) {
      const bool crosses = side == Side::Buy ? *best <= limit : *best >= limit;
      if (!crosses) break;
    }
    const auto maker_id = book_.front(contra);
    const Order* maker = book_.find(*maker_id);
    const Qty q = std::min(remaining, maker->qty);
    const Price px = maker->price;
    book_.execute(*maker_id, q);
    fills.push_back(Fill{id, *maker_id, side, px, q});
    remaining -= q;
  }
  return qty - remaining;
}

Qty MatchingEngine::submit_limit(OrderId id, Side side, Price price, Qty qty,
                                 std::vector<Fill>& fills) {
  if (qty <= 0 || price <= 0 || book_.find(id) != nullptr) return 0;
  const Qty filled = match(id, side, price, true, qty, fills);
  const Qty rest = qty - filled;
  if (rest > 0 && book_.add(id, side, price, rest)) return rest;
  return 0;
}

Qty MatchingEngine::submit_market(OrderId id, Side side, Qty qty, std::vector<Fill>& fills) {
  if (qty <= 0) return 0;
  return match(id, side, 0, false, qty, fills);
}

}  // namespace tf
