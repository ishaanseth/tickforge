#include "tickforge/replay.hpp"

namespace tf {

TapeRow Replayer::make_row(const Event& e) const {
  TapeRow r{};
  r.ts = e.ts;
  r.id = e.id;
  r.price = e.price;
  r.qty = e.qty;
  r.type = e.type;
  r.side = e.side;
  if (e.ts >= kOpenNs && e.ts < kCloseNs) r.flags |= tape_flags::kRegular;
  return r;
}

void Replayer::finish_row(TapeRow& r) const {
  const auto bb = book_.best_bid();
  const auto ba = book_.best_ask();
  r.bid = bb.value_or(0);
  r.ask = ba.value_or(0);
  r.bid_size = bb ? book_.level_qty(Side::Buy, *bb) : 0;
  r.ask_size = ba ? book_.level_qty(Side::Sell, *ba) : 0;
  if (book_.crossed()) r.flags |= tape_flags::kCrossedAfter;
}

void Replayer::apply(const Event& e, std::vector<TapeRow>* tape) {
  ++stats_.events;
  if (e.ts < last_ts_) ++stats_.non_monotonic_ts;
  last_ts_ = e.ts;
  const bool regular = e.ts >= kOpenNs && e.ts < kCloseNs;
  const auto type = static_cast<EventType>(e.type);

  // Resolves the touched resting order (side, price, priority, queue position)
  // before the book changes.
  auto resolve = [&](TapeRow& r, OrderId id) -> const Order* {
    const Order* o = book_.find(id);
    if (o == nullptr) {
      r.flags |= tape_flags::kUnknownRef;
      ++stats_.unknown_refs;
      return nullptr;
    }
    r.side = static_cast<std::uint8_t>(o->side);
    r.price = o->price;
    r.seq = o->seq;
    r.level_before = book_.level_qty(o->side, o->price);
    r.ahead = book_.queue_ahead(id);
    const auto best = book_.best(o->side);
    if (best && *best == o->price) r.flags |= tape_flags::kAtBest;
    if (r.ahead == 0) r.flags |= tape_flags::kAtFront;
    return o;
  };

  switch (type) {
    case EventType::Add: {
      ++stats_.adds;
      TapeRow r = make_row(e);
      const auto side = static_cast<Side>(e.side);
      r.level_before = book_.level_qty(side, e.price);
      r.ahead = r.level_before;
      r.seq = book_.next_seq();
      const auto best = book_.best(side);
      if (!best || (side == Side::Buy ? e.price >= *best : e.price <= *best)) r.flags |= tape_flags::kAtBest;
      if (book_.add(e.id, side, e.price, e.qty)) {
        stats_.shares_added += e.qty;
      } else {
        ++stats_.duplicate_adds;
      }
      if (tape != nullptr) {
        finish_row(r);
        tape->push_back(r);
      }
      break;
    }
    case EventType::Execute:
    case EventType::ExecutePrice: {
      TapeRow r = make_row(e);
      const Order* o = resolve(r, e.id);
      if (type == EventType::Execute) {
        ++stats_.executes;
        if (regular && o != nullptr) {
          ++stats_.regular_executes;
          if (!(r.flags & tape_flags::kAtBest)) ++stats_.exec_not_at_best;
          if (!(r.flags & tape_flags::kAtFront)) ++stats_.exec_not_at_front;
        }
      } else {
        ++stats_.executes_with_price;
        r.price = e.price;  // the trade price, which differs from the order's
      }
      if (o != nullptr) {
        if (e.qty > o->qty) ++stats_.over_executions;
        stats_.shares_executed += book_.execute(e.id, e.qty);
      }
      if (tape != nullptr) {
        finish_row(r);
        tape->push_back(r);
      }
      break;
    }
    case EventType::Cancel:
    case EventType::Delete: {
      TapeRow r = make_row(e);
      const Order* o = resolve(r, e.id);
      if (o != nullptr) {
        Qty removed = 0;
        if (type == EventType::Cancel) {
          ++stats_.cancels;
          if (e.qty > o->qty) ++stats_.over_cancels;
          removed = book_.cancel(e.id, e.qty);
        } else {
          ++stats_.deletes;
          removed = book_.remove(e.id);
        }
        r.qty = removed;
        stats_.shares_cancelled += removed;
      }
      if (tape != nullptr) {
        finish_row(r);
        tape->push_back(r);
      }
      break;
    }
    case EventType::Replace: {
      ++stats_.replaces;
      TapeRow out = make_row(e);
      out.flags |= tape_flags::kReplaceOut;
      const Order* o = resolve(out, e.id);
      if (o == nullptr) {
        if (tape != nullptr) {
          finish_row(out);
          tape->push_back(out);
        }
        break;
      }
      const Side side = o->side;
      out.qty = o->qty;
      const Qty removed = book_.remove(e.id);
      stats_.shares_cancelled += removed;
      if (tape != nullptr) {
        finish_row(out);
        tape->push_back(out);
      }
      TapeRow in = make_row(e);
      in.id = e.new_id;
      in.side = static_cast<std::uint8_t>(side);
      in.flags |= tape_flags::kReplaceIn;
      in.level_before = book_.level_qty(side, e.price);
      in.ahead = in.level_before;
      in.seq = book_.next_seq();
      const auto best = book_.best(side);
      if (!best || (side == Side::Buy ? e.price >= *best : e.price <= *best)) in.flags |= tape_flags::kAtBest;
      if (book_.add(e.new_id, side, e.price, e.qty)) {
        stats_.shares_added += e.qty;
      } else {
        ++stats_.duplicate_adds;
      }
      if (tape != nullptr) {
        finish_row(in);
        tape->push_back(in);
      }
      break;
    }
    case EventType::HiddenTrade:
    case EventType::CrossTrade:
    case EventType::TradingAction: {
      if (type == EventType::HiddenTrade) ++stats_.hidden_trades;
      if (type == EventType::CrossTrade) ++stats_.cross_trades;
      if (tape != nullptr) {
        TapeRow r = make_row(e);
        finish_row(r);
        tape->push_back(r);
      }
      break;
    }
  }
  if (regular && book_.crossed()) ++stats_.crossed_events_regular;
}

}  // namespace tf
