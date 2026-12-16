#include "tickforge/order_book.hpp"

#include <algorithm>

namespace tf {

OrderBook::OrderBook(std::size_t reserve_orders) : ids_(reserve_orders * 2) {
  pool_.reserve(reserve_orders);
}

std::uint32_t OrderBook::alloc_slot() {
  if (!free_.empty()) {
    const std::uint32_t s = free_.back();
    free_.pop_back();
    return s;
  }
  pool_.emplace_back();
  return static_cast<std::uint32_t>(pool_.size() - 1);
}

bool OrderBook::add(OrderId id, Side side, Price price, Qty qty) {
  if (qty <= 0 || price <= 0) return false;
  if (ids_.find(id) != FlatIdMap::kNotFound) return false;
  const std::uint32_t s = alloc_slot();
  Level* lvl = nullptr;
  if (side == Side::Buy) {
    auto [it, inserted] = bids_.try_emplace(price);
    lvl = &it->second;
    if (inserted) lvl->price = price;
    bid_total_ += qty;
  } else {
    auto [it, inserted] = asks_.try_emplace(price);
    lvl = &it->second;
    if (inserted) lvl->price = price;
    ask_total_ += qty;
  }
  Order& o = pool_[s];
  o = Order{id, price, qty, seq_++, side, lvl->tail, kNil, lvl};
  if (lvl->tail != kNil) {
    pool_[lvl->tail].next = s;
  } else {
    lvl->head = s;
  }
  lvl->tail = s;
  lvl->qty += qty;
  ++lvl->count;
  ids_.insert(id, s);
  return true;
}

void OrderBook::unlink_and_free(std::uint32_t s) {
  Order& o = pool_[s];
  Level* lvl = o.level;
  if (o.prev != kNil) {
    pool_[o.prev].next = o.next;
  } else {
    lvl->head = o.next;
  }
  if (o.next != kNil) {
    pool_[o.next].prev = o.prev;
  } else {
    lvl->tail = o.prev;
  }
  --lvl->count;
  ids_.erase(o.id);
  if (lvl->count == 0) {
    if (o.side == Side::Buy) {
      bids_.erase(lvl->price);
    } else {
      asks_.erase(lvl->price);
    }
  }
  o.level = nullptr;
  free_.push_back(s);
}

Qty OrderBook::cancel(OrderId id, Qty qty) {
  const std::uint32_t s = ids_.find(id);
  if (s == FlatIdMap::kNotFound || qty <= 0) return 0;
  Order& o = pool_[s];
  const Qty removed = std::min(qty, o.qty);
  o.qty -= removed;
  o.level->qty -= removed;
  (o.side == Side::Buy ? bid_total_ : ask_total_) -= removed;
  if (o.qty == 0) unlink_and_free(s);
  return removed;
}

Qty OrderBook::remove(OrderId id) {
  const std::uint32_t s = ids_.find(id);
  if (s == FlatIdMap::kNotFound) return 0;
  return cancel(id, pool_[s].qty);
}

Qty OrderBook::execute(OrderId id, Qty qty) { return cancel(id, qty); }

bool OrderBook::replace(OrderId old_id, OrderId new_id, Price price, Qty qty) {
  const std::uint32_t s = ids_.find(old_id);
  if (s == FlatIdMap::kNotFound) return false;
  if (old_id != new_id && ids_.find(new_id) != FlatIdMap::kNotFound) return false;
  const Side side = pool_[s].side;
  remove(old_id);
  return add(new_id, side, price, qty);
}

std::optional<Price> OrderBook::best_bid() const noexcept {
  if (bids_.empty()) return std::nullopt;
  return bids_.begin()->first;
}

std::optional<Price> OrderBook::best_ask() const noexcept {
  if (asks_.empty()) return std::nullopt;
  return asks_.begin()->first;
}

Qty OrderBook::level_qty(Side side, Price price) const {
  if (side == Side::Buy) {
    auto it = bids_.find(price);
    return it == bids_.end() ? 0 : it->second.qty;
  }
  auto it = asks_.find(price);
  return it == asks_.end() ? 0 : it->second.qty;
}

std::size_t OrderBook::depth_into(Side side, LevelView* out, std::size_t levels) const noexcept {
  std::size_t k = 0;
  auto collect = [&](const auto& m) {
    for (auto it = m.begin(); it != m.end() && k < levels; ++it, ++k) {
      out[k] = LevelView{it->first, it->second.qty, it->second.count};
    }
  };
  if (side == Side::Buy) {
    collect(bids_);
  } else {
    collect(asks_);
  }
  return k;
}

std::vector<LevelView> OrderBook::depth(Side side, std::size_t levels) const {
  std::vector<LevelView> out;
  out.reserve(levels);
  auto collect = [&](const auto& m) {
    for (const auto& [p, l] : m) {
      if (out.size() >= levels) break;
      out.push_back(LevelView{p, l.qty, l.count});
    }
  };
  if (side == Side::Buy) {
    collect(bids_);
  } else {
    collect(asks_);
  }
  return out;
}

const Order* OrderBook::find(OrderId id) const noexcept {
  const std::uint32_t s = ids_.find(id);
  return s == FlatIdMap::kNotFound ? nullptr : &pool_[s];
}

Qty OrderBook::queue_ahead(OrderId id) const {
  const std::uint32_t s = ids_.find(id);
  if (s == FlatIdMap::kNotFound) return 0;
  Qty ahead = 0;
  for (std::uint32_t c = pool_[s].level->head; c != s && c != kNil; c = pool_[c].next) {
    ahead += pool_[c].qty;
  }
  return ahead;
}

std::optional<OrderId> OrderBook::front(Side side) const noexcept {
  if (side == Side::Buy) {
    if (bids_.empty()) return std::nullopt;
    return pool_[bids_.begin()->second.head].id;
  }
  if (asks_.empty()) return std::nullopt;
  return pool_[asks_.begin()->second.head].id;
}

bool OrderBook::crossed() const noexcept {
  if (bids_.empty() || asks_.empty()) return false;
  return bids_.begin()->first >= asks_.begin()->first;
}

void OrderBook::clear() {
  bids_.clear();
  asks_.clear();
  pool_.clear();
  free_.clear();
  ids_.clear();
  bid_total_ = 0;
  ask_total_ = 0;
}

void OrderBook::for_each(Side side, const std::function<void(const Order&)>& fn) const {
  auto walk = [&](const auto& m) {
    for (const auto& [p, l] : m) {
      for (std::uint32_t c = l.head; c != kNil; c = pool_[c].next) fn(pool_[c]);
    }
  };
  if (side == Side::Buy) {
    walk(bids_);
  } else {
    walk(asks_);
  }
}

}  // namespace tf
