#include "tickforge/itch.hpp"

#include <zlib.h>

#include <algorithm>
#include <cstring>
#include <stdexcept>

namespace tf::itch {
namespace {

constexpr int kHeader = 11;  // type(1) locate(2) tracking(2) timestamp(6)

Side side_of(std::uint8_t c) { return c == 'S' ? Side::Sell : Side::Buy; }

void header(std::vector<std::uint8_t>& out, char type, std::uint16_t locate, Timestamp ts) {
  out.push_back(static_cast<std::uint8_t>(type));
  put_be(out, locate, 2);
  put_be(out, 0, 2);
  put_be(out, static_cast<std::uint64_t>(ts), 6);
}

void put_symbol(std::vector<std::uint8_t>& out, std::string_view sym) {
  for (std::size_t i = 0; i < 8; ++i) {
    out.push_back(static_cast<std::uint8_t>(i < sym.size() ? sym[i] : ' '));
  }
}

std::string_view trim_symbol(const std::uint8_t* p) {
  std::size_t n = 8;
  while (n > 0 && p[n - 1] == ' ') --n;
  return {reinterpret_cast<const char*>(p), n};
}

}  // namespace

bool decode_message(const std::uint8_t* msg, std::size_t len,
                    const std::function<bool(std::uint16_t)>& want_locate,
                    const std::function<void(const Event&)>& on_event,
                    const std::function<void(std::uint16_t, std::string_view)>& on_directory,
                    Stats& stats) {
  if (len < 1) return false;
  const char type = static_cast<char>(msg[0]);
  ++stats.messages;
  ++stats.by_type[static_cast<std::uint8_t>(type) & 0x7F];
  const int expected = message_length(type);
  if (expected < 0) {
    ++stats.unknown_types;
    return true;  // forward-compatible: skip by framed length
  }
  if (static_cast<int>(len) < expected) return false;
  const auto locate = static_cast<std::uint16_t>(be(msg + 1, 2));
  const auto ts = static_cast<Timestamp>(be(msg + 5, 6));
  const std::uint8_t* b = msg + kHeader;

  if (type == 'R') {
    if (on_directory) on_directory(locate, trim_symbol(b));
    return true;
  }
  if (!want_locate(locate)) return true;

  Event e{};
  e.ts = ts;
  e.locate = locate;
  switch (type) {
    case 'A':
    case 'F':
      e.type = static_cast<std::uint8_t>(EventType::Add);
      e.id = be(b, 8);
      e.side = static_cast<std::uint8_t>(side_of(b[8]));
      e.qty = static_cast<Qty>(be(b + 9, 4));
      e.price = static_cast<Price>(be(b + 21, 4));
      break;
    case 'E':
      e.type = static_cast<std::uint8_t>(EventType::Execute);
      e.id = be(b, 8);
      e.qty = static_cast<Qty>(be(b + 8, 4));
      e.new_id = be(b + 12, 8);  // match number
      break;
    case 'C':
      e.type = static_cast<std::uint8_t>(EventType::ExecutePrice);
      e.id = be(b, 8);
      e.qty = static_cast<Qty>(be(b + 8, 4));
      e.new_id = be(b + 12, 8);
      e.pad = b[20];  // printable flag
      e.price = static_cast<Price>(be(b + 21, 4));
      break;
    case 'X':
      e.type = static_cast<std::uint8_t>(EventType::Cancel);
      e.id = be(b, 8);
      e.qty = static_cast<Qty>(be(b + 8, 4));
      break;
    case 'D':
      e.type = static_cast<std::uint8_t>(EventType::Delete);
      e.id = be(b, 8);
      break;
    case 'U':
      e.type = static_cast<std::uint8_t>(EventType::Replace);
      e.id = be(b, 8);
      e.new_id = be(b + 8, 8);
      e.qty = static_cast<Qty>(be(b + 16, 4));
      e.price = static_cast<Price>(be(b + 20, 4));
      break;
    case 'P':
      e.type = static_cast<std::uint8_t>(EventType::HiddenTrade);
      e.id = be(b + 25, 8);  // match number
      e.side = static_cast<std::uint8_t>(side_of(b[8]));
      e.qty = static_cast<Qty>(be(b + 9, 4));
      e.price = static_cast<Price>(be(b + 21, 4));
      break;
    case 'Q':
      e.type = static_cast<std::uint8_t>(EventType::CrossTrade);
      e.qty = static_cast<Qty>(be(b, 8));
      e.price = static_cast<Price>(be(b + 16, 4));
      e.id = be(b + 20, 8);
      e.pad = b[28];  // cross type
      break;
    case 'H':
      e.type = static_cast<std::uint8_t>(EventType::TradingAction);
      e.price = b[8];  // trading state: H halted, P paused, Q quotation, T trading
      break;
    default:
      return true;
  }
  ++stats.emitted;
  on_event(e);
  return true;
}

Stats parse_file(const std::string& path, const std::vector<std::string>& symbols,
                 const std::function<void(const std::string& symbol, const Event&)>& on_event) {
  gzFile f = gzopen(path.c_str(), "rb");
  if (f == nullptr) throw std::runtime_error("cannot open " + path);
  gzbuffer(f, 1 << 20);

  std::unordered_set<std::string> wanted(symbols.begin(), symbols.end());
  std::vector<std::string> locate_symbol(65536);
  std::vector<std::uint8_t> want(65536, 0);

  Stats stats;
  std::vector<std::uint8_t> buf(1 << 22);
  std::size_t have = 0;
  std::size_t pos = 0;
  auto want_locate = [&](std::uint16_t l) { return want[l] != 0; };
  auto on_dir = [&](std::uint16_t l, std::string_view sym) {
    locate_symbol[l] = std::string(sym);
    want[l] = wanted.count(locate_symbol[l]) ? 1 : 0;
  };
  auto emit = [&](const Event& e) { on_event(locate_symbol[e.locate], e); };

  bool eof = false;
  while (true) {
    if (have - pos < 70000 && !eof) {
      std::memmove(buf.data(), buf.data() + pos, have - pos);
      have -= pos;
      pos = 0;
      const int n = gzread(f, buf.data() + have, static_cast<unsigned>(buf.size() - have));
      if (n < 0) {
        gzclose(f);
        throw std::runtime_error("gzip read error in " + path);
      }
      if (n == 0) eof = true;
      have += static_cast<std::size_t>(n);
    }
    if (have - pos < 2) break;
    const auto mlen = static_cast<std::size_t>(be(buf.data() + pos, 2));
    if (mlen == 0) {
      pos += 2;
      continue;
    }
    if (have - pos < 2 + mlen) {
      if (eof) break;  // truncated tail
      continue;
    }
    if (!decode_message(buf.data() + pos + 2, mlen, want_locate, emit, on_dir, stats)) {
      gzclose(f);
      throw std::runtime_error("malformed ITCH message");
    }
    stats.bytes += 2 + mlen;
    pos += 2 + mlen;
  }
  gzclose(f);
  return stats;
}

std::vector<std::uint8_t> encode_directory(std::uint16_t locate, Timestamp ts, std::string_view symbol) {
  std::vector<std::uint8_t> o;
  header(o, 'R', locate, ts);
  put_symbol(o, symbol);
  while (o.size() < 39) o.push_back(0);
  return o;
}

std::vector<std::uint8_t> encode_add(std::uint16_t locate, Timestamp ts, OrderId id, Side side, Qty qty,
                                     std::string_view symbol, Price price) {
  std::vector<std::uint8_t> o;
  header(o, 'A', locate, ts);
  put_be(o, id, 8);
  o.push_back(side == Side::Buy ? 'B' : 'S');
  put_be(o, static_cast<std::uint64_t>(qty), 4);
  put_symbol(o, symbol);
  put_be(o, static_cast<std::uint64_t>(price), 4);
  return o;
}

std::vector<std::uint8_t> encode_execute(std::uint16_t locate, Timestamp ts, OrderId id, Qty qty,
                                         std::uint64_t match) {
  std::vector<std::uint8_t> o;
  header(o, 'E', locate, ts);
  put_be(o, id, 8);
  put_be(o, static_cast<std::uint64_t>(qty), 4);
  put_be(o, match, 8);
  return o;
}

std::vector<std::uint8_t> encode_execute_price(std::uint16_t locate, Timestamp ts, OrderId id, Qty qty,
                                               std::uint64_t match, Price price) {
  std::vector<std::uint8_t> o;
  header(o, 'C', locate, ts);
  put_be(o, id, 8);
  put_be(o, static_cast<std::uint64_t>(qty), 4);
  put_be(o, match, 8);
  o.push_back('Y');
  put_be(o, static_cast<std::uint64_t>(price), 4);
  return o;
}

std::vector<std::uint8_t> encode_cancel(std::uint16_t locate, Timestamp ts, OrderId id, Qty qty) {
  std::vector<std::uint8_t> o;
  header(o, 'X', locate, ts);
  put_be(o, id, 8);
  put_be(o, static_cast<std::uint64_t>(qty), 4);
  return o;
}

std::vector<std::uint8_t> encode_delete(std::uint16_t locate, Timestamp ts, OrderId id) {
  std::vector<std::uint8_t> o;
  header(o, 'D', locate, ts);
  put_be(o, id, 8);
  return o;
}

std::vector<std::uint8_t> encode_replace(std::uint16_t locate, Timestamp ts, OrderId old_id, OrderId new_id,
                                         Qty qty, Price price) {
  std::vector<std::uint8_t> o;
  header(o, 'U', locate, ts);
  put_be(o, old_id, 8);
  put_be(o, new_id, 8);
  put_be(o, static_cast<std::uint64_t>(qty), 4);
  put_be(o, static_cast<std::uint64_t>(price), 4);
  return o;
}

std::vector<std::uint8_t> frame(const std::vector<std::uint8_t>& body) {
  std::vector<std::uint8_t> o;
  o.reserve(body.size() + 2);
  put_be(o, body.size(), 2);
  o.insert(o.end(), body.begin(), body.end());
  return o;
}

}  // namespace tf::itch
