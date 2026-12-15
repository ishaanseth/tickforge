#pragma once
// Nasdaq TotalView-ITCH 5.0 decoder.
//
// The binary file format Nasdaq publishes is a stream of messages, each
// preceded by a 2-byte big-endian length. All integer fields are big-endian.
// Only the order-level messages a book needs are decoded; everything else is
// skipped by length. See the "Nasdaq TotalView-ITCH 5.0" specification.
#include <array>
#include <cstdint>
#include <functional>
#include <string>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "tickforge/types.hpp"

namespace tf::itch {

inline std::uint64_t be(const std::uint8_t* p, int n) noexcept {
  std::uint64_t v = 0;
  for (int i = 0; i < n; ++i) v = (v << 8) | p[i];
  return v;
}

inline void put_be(std::vector<std::uint8_t>& out, std::uint64_t v, int n) {
  for (int i = n - 1; i >= 0; --i) out.push_back(static_cast<std::uint8_t>((v >> (8 * i)) & 0xFF));
}

// Fixed message lengths in ITCH 5.0 (excluding the 2-byte length prefix).
inline constexpr int message_length(char type) noexcept {
  switch (type) {
    case 'S': return 12;
    case 'R': return 39;
    case 'H': return 25;
    case 'Y': return 20;
    case 'L': return 26;
    case 'V': return 35;
    case 'W': return 12;
    case 'K': return 28;
    case 'J': return 35;
    case 'h': return 21;
    case 'A': return 36;
    case 'F': return 40;
    case 'E': return 31;
    case 'C': return 36;
    case 'X': return 23;
    case 'D': return 19;
    case 'U': return 35;
    case 'P': return 44;
    case 'Q': return 40;
    case 'B': return 19;
    case 'I': return 50;
    case 'N': return 20;
    case 'O': return 48;
    default: return -1;
  }
}

struct Stats {
  std::uint64_t messages = 0;
  std::uint64_t bytes = 0;
  std::uint64_t emitted = 0;
  std::uint64_t unknown_types = 0;
  std::array<std::uint64_t, 128> by_type{};
};

// Decodes one message body (without the length prefix). Calls `on_event` for
// order-level messages whose stock locate is accepted by `want_locate`.
// Stock directory ('R') messages are reported through `on_directory` so callers
// can map symbols to locate codes. Returns false for a malformed message.
bool decode_message(const std::uint8_t* msg, std::size_t len,
                    const std::function<bool(std::uint16_t)>& want_locate,
                    const std::function<void(const Event&)>& on_event,
                    const std::function<void(std::uint16_t, std::string_view)>& on_directory,
                    Stats& stats);

// Streams a (optionally gzip-compressed) ITCH file. `symbols` selects stocks by
// ticker; locate codes are learned from 'R' messages, which precede all order
// messages in a Nasdaq file. Events are delivered in file order.
Stats parse_file(const std::string& path, const std::vector<std::string>& symbols,
                 const std::function<void(const std::string& symbol, const Event&)>& on_event);

// ---- Encoders (used by tests and the synthetic ITCH writer) ----------------
std::vector<std::uint8_t> encode_directory(std::uint16_t locate, Timestamp ts, std::string_view symbol);
std::vector<std::uint8_t> encode_add(std::uint16_t locate, Timestamp ts, OrderId id, Side side, Qty qty,
                                     std::string_view symbol, Price price);
std::vector<std::uint8_t> encode_execute(std::uint16_t locate, Timestamp ts, OrderId id, Qty qty,
                                         std::uint64_t match);
std::vector<std::uint8_t> encode_execute_price(std::uint16_t locate, Timestamp ts, OrderId id, Qty qty,
                                               std::uint64_t match, Price price);
std::vector<std::uint8_t> encode_cancel(std::uint16_t locate, Timestamp ts, OrderId id, Qty qty);
std::vector<std::uint8_t> encode_delete(std::uint16_t locate, Timestamp ts, OrderId id);
std::vector<std::uint8_t> encode_replace(std::uint16_t locate, Timestamp ts, OrderId old_id, OrderId new_id,
                                         Qty qty, Price price);
// Prepends the 2-byte length that the file format uses.
std::vector<std::uint8_t> frame(const std::vector<std::uint8_t>& body);

}  // namespace tf::itch
