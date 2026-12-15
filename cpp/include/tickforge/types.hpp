#pragma once
// Core value types shared by every tickforge component.
#include <cstdint>

namespace tf {

// Prices are integers in units of 1e-4 dollars, exactly as TotalView-ITCH 5.0
// carries them (Price(4)). $1.00 == 10'000. One cent tick == 100.
using Price = std::int64_t;
using Qty = std::int64_t;
using OrderId = std::uint64_t;
using Timestamp = std::int64_t;  // nanoseconds since midnight (ITCH convention)

inline constexpr Price kPriceScale = 10'000;
inline constexpr Price kCentTick = 100;

enum class Side : std::uint8_t { Buy = 0, Sell = 1 };

constexpr Side opposite(Side s) noexcept { return s == Side::Buy ? Side::Sell : Side::Buy; }

// Normalised L3 event: the compact on-disk record produced by tf_extract and
// consumed by the replayer. One record per ITCH order-level message.
enum class EventType : std::uint8_t {
  Add = 'A',          // new visible limit order (ITCH A and F)
  Execute = 'E',      // execution of a resting visible order at its own price
  ExecutePrice = 'C', // execution at a price other than the order's (crosses)
  Cancel = 'X',       // partial cancel
  Delete = 'D',       // full delete
  Replace = 'U',      // cancel-replace (new id, new price, new size)
  HiddenTrade = 'P',  // execution against a non-displayed order
  CrossTrade = 'Q',   // opening/closing/IPO cross
  TradingAction = 'H' // halt/resume (price field carries the state char)
};

#pragma pack(push, 1)
struct Event {
  Timestamp ts;        // ns since midnight
  OrderId id;          // order reference (or match number for P/Q)
  OrderId new_id;      // replacement reference for U, else 0
  std::int64_t price;  // 1e-4 dollars; for E this is 0 (filled from the book)
  std::int64_t qty;    // shares
  std::uint8_t type;   // EventType
  std::uint8_t side;   // Side (Buy=0/Sell=1) where meaningful
  std::uint16_t locate;
  std::uint32_t pad;
};
#pragma pack(pop)
static_assert(sizeof(Event) == 48, "Event must stay a fixed 48-byte record");

}  // namespace tf
