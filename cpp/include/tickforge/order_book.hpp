#pragma once
// Price-time priority limit order book (L3: every order is tracked).
//
// Layout: each side is a std::map of price levels (pointer-stable), each level
// holds an intrusive doubly linked FIFO of orders stored in a contiguous pool.
// Order ids map to pool slots through FlatIdMap, so cancel/execute by id is O(1)
// and best-price access is O(1) amortised.
#include <cstdint>
#include <functional>
#include <map>
#include <optional>
#include <utility>
#include <vector>

#include "tickforge/flat_id_map.hpp"
#include "tickforge/types.hpp"

namespace tf {

inline constexpr std::uint32_t kNil = 0xFFFFFFFFu;

struct Level;

struct Order {
  OrderId id = 0;
  Price price = 0;
  Qty qty = 0;            // remaining visible shares
  std::uint64_t seq = 0;  // arrival sequence number (priority)
  Side side = Side::Buy;
  std::uint32_t prev = kNil;
  std::uint32_t next = kNil;
  Level* level = nullptr;
};

struct Level {
  Price price = 0;
  Qty qty = 0;
  std::uint32_t count = 0;
  std::uint32_t head = kNil;
  std::uint32_t tail = kNil;
};

struct LevelView {
  Price price;
  Qty qty;
  std::uint32_t count;
};

class OrderBook {
 public:
  explicit OrderBook(std::size_t reserve_orders = 1 << 16);

  // Adds a resting order at the back of its price level. Returns false (and
  // changes nothing) for a duplicate id or a non-positive quantity/price.
  bool add(OrderId id, Side side, Price price, Qty qty);
  // Reduces an order by up to `qty`; removes it at zero. Returns shares removed.
  Qty cancel(OrderId id, Qty qty);
  // Removes an order entirely. Returns the shares it still had.
  Qty remove(OrderId id);
  // Executes up to `qty` shares of a resting order. Returns shares executed.
  Qty execute(OrderId id, Qty qty);
  // Cancel-replace: removes `old_id`, adds `new_id` at the back of `price`.
  bool replace(OrderId old_id, OrderId new_id, Price price, Qty qty);

  [[nodiscard]] std::optional<Price> best_bid() const noexcept;
  [[nodiscard]] std::optional<Price> best_ask() const noexcept;
  [[nodiscard]] std::optional<Price> best(Side side) const noexcept {
    return side == Side::Buy ? best_bid() : best_ask();
  }
  [[nodiscard]] Qty level_qty(Side side, Price price) const;
  [[nodiscard]] std::vector<LevelView> depth(Side side, std::size_t levels) const;
  // Writes up to `levels` best levels of `side` into `out`; returns how many.
  std::size_t depth_into(Side side, LevelView* out, std::size_t levels) const noexcept;
  [[nodiscard]] const Order* find(OrderId id) const noexcept;
  // Shares resting ahead of `id` in its level (strictly earlier priority).
  [[nodiscard]] Qty queue_ahead(OrderId id) const;
  // Id of the oldest order at the best price of `side`, if any.
  [[nodiscard]] std::optional<OrderId> front(Side side) const noexcept;

  [[nodiscard]] std::size_t order_count() const noexcept { return ids_.size(); }
  [[nodiscard]] Qty total_qty(Side side) const noexcept {
    return side == Side::Buy ? bid_total_ : ask_total_;
  }
  [[nodiscard]] std::size_t level_count(Side side) const noexcept {
    return side == Side::Buy ? bids_.size() : asks_.size();
  }
  [[nodiscard]] bool crossed() const noexcept;
  [[nodiscard]] std::uint64_t next_seq() const noexcept { return seq_; }

  void clear();

  // Visits every order of one side, best price first, FIFO inside a level.
  void for_each(Side side, const std::function<void(const Order&)>& fn) const;

 private:
  using BidMap = std::map<Price, Level, std::greater<Price>>;
  using AskMap = std::map<Price, Level, std::less<Price>>;

  std::uint32_t alloc_slot();
  void unlink_and_free(std::uint32_t slot);

  BidMap bids_;
  AskMap asks_;
  std::vector<Order> pool_;
  std::vector<std::uint32_t> free_;
  FlatIdMap ids_;
  std::uint64_t seq_ = 0;
  Qty bid_total_ = 0;
  Qty ask_total_ = 0;
};

}  // namespace tf
