// tf_scan: one pass over a full Nasdaq TotalView-ITCH 5.0 day, keeping the book
// of every stock, and writing what the cross-sectional strategy studies need:
//
//   directory.csv   one row per stock: locate, symbol, market category, ETP flag, ...
//   noii.bin        every Net Order Imbalance Indicator message (opening and closing
//                   crosses)
//   noii_book.bin   for NOII messages with a buy or sell imbalance of at least
//                   MIN_IMB shares: the stock's top 3 levels LAT1 and LAT2 after
//                   the message (what a trader reacting with that latency sees)
//   cross.bin       every cross print (opening, closing, halt/IPO), with the
//                   continuous top of book just before it
//   snap_slow.bin   top of book and cumulative volume, signed volume and level-1
//                   order-flow imbalance every SLOW_NS for the symbols in a list
//   snap_fast.bin   the same every FAST_NS for a shorter list
//   daily.csv       per stock: visible and hidden volume, trades
//
//   tf_scan <itch.gz | -> <out_dir> <slow_symbols.txt> <fast_symbols.txt>
//
// Reading "-" takes the gzip stream on stdin, so a download can be piped straight
// in without storing the file.
#include <zlib.h>

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>

#include "tickforge/itch.hpp"
#include "tickforge/order_book.hpp"

namespace {

using tf::Price;
using tf::Qty;
using tf::Side;
using tf::Timestamp;
using tf::itch::be;

constexpr Timestamp kSec = 1'000'000'000;
constexpr Timestamp kLat1 = 1'000'000;     // 1 ms
constexpr Timestamp kLat2 = 100'000'000;   // 100 ms
constexpr Timestamp kSlow = kSec;          // 1 s
constexpr Timestamp kFast = 100'000'000;   // 100 ms
constexpr Timestamp kSnapStart = 9 * 3600 * kSec + 30 * 60 * kSec;
constexpr Timestamp kSnapEnd = 16 * 3600 * kSec;
constexpr int kDepth = 3;
constexpr std::int64_t kMinImb = 500;

#pragma pack(push, 1)
struct Top {
  std::int64_t bid[kDepth];
  std::int64_t bsz[kDepth];
  std::int64_t ask[kDepth];
  std::int64_t asz[kDepth];
};
struct NoiiRec {
  std::int64_t ts;
  std::uint16_t locate;
  char dir;         // B, S, N (no imbalance), O (insufficient orders)
  char cross_type;  // O opening, C closing, H halt/IPO
  char pvi;         // price variation indicator
  char pad[3];
  std::int64_t paired;
  std::int64_t imbalance;
  std::int64_t far_px;
  std::int64_t near_px;
  std::int64_t ref_px;
};
struct NoiiBook {
  std::uint32_t idx;  // row in noii.bin
  std::uint32_t pad;
  Top lat1;  // LAT1 after the message
  Top lat2;  // LAT2 after the message
};
struct CrossRec {
  std::int64_t ts;
  std::uint16_t locate;
  char type;
  char pad[5];
  std::int64_t shares;
  std::int64_t price;
  std::int64_t bid;
  std::int64_t bsz;
  std::int64_t ask;
  std::int64_t asz;
};
struct SnapRec {
  std::int64_t ts;
  std::uint16_t locate;
  char pad[6];
  std::int64_t bid;
  std::int64_t bsz;
  std::int64_t ask;
  std::int64_t asz;
  std::int64_t volume;      // visible + hidden shares traded in continuous trading
  std::int64_t signed_vol;  // buyer- minus seller-initiated visible shares
  std::int64_t ofi;         // cumulative level-1 order-flow imbalance (Cont et al.)
  std::int64_t trades;
};
#pragma pack(pop)
static_assert(sizeof(NoiiRec) == 56, "NoiiRec layout");
static_assert(sizeof(NoiiBook) == 8 + 2 * 96, "NoiiBook layout");
static_assert(sizeof(CrossRec) == 64, "CrossRec layout");
static_assert(sizeof(SnapRec) == 80, "SnapRec layout");

struct Dir {
  std::string symbol;
  char market = ' ';
  char fin_status = ' ';
  std::uint32_t round_lot = 0;
  char issue_class = ' ';
  char etp = ' ';
  char luld_tier = ' ';
};

struct Stock {
  std::unique_ptr<tf::OrderBook> book;
  // level 1 last seen, for OFI
  Price pb = 0, pa = 0;
  Qty pbs = 0, pas = 0;
  std::int64_t volume = 0, hidden = 0, signed_vol = 0, ofi = 0, trades = 0;
  bool tracked = false;
};

void fill_top(const tf::OrderBook* b, Top& t) {
  std::memset(&t, 0, sizeof(t));
  if (b == nullptr) return;
  tf::LevelView lv[kDepth];
  std::size_t n = b->depth_into(Side::Buy, lv, kDepth);
  for (std::size_t i = 0; i < n; ++i) {
    t.bid[i] = lv[i].price;
    t.bsz[i] = lv[i].qty;
  }
  n = b->depth_into(Side::Sell, lv, kDepth);
  for (std::size_t i = 0; i < n; ++i) {
    t.ask[i] = lv[i].price;
    t.asz[i] = lv[i].qty;
  }
}

std::unordered_set<std::string> read_list(const std::string& path) {
  std::unordered_set<std::string> s;
  std::ifstream f(path);
  if (!f) throw std::runtime_error("cannot read " + path);
  std::string w;
  while (f >> w) {
    if (!w.empty() && w[0] != '#') s.insert(w);
  }
  return s;
}

std::string trim8(const std::uint8_t* p) {
  std::size_t n = 8;
  while (n > 0 && p[n - 1] == ' ') --n;
  return {reinterpret_cast<const char*>(p), n};
}

}  // namespace

int main(int argc, char** argv) {
  if (argc < 5) {
    std::cerr << "usage: tf_scan <itch.gz|-> <out_dir> <slow_symbols.txt> <fast_symbols.txt>\n";
    return 2;
  }
  const std::string in = argv[1];
  const std::filesystem::path out = argv[2];
  std::filesystem::create_directories(out);
  const auto slow_set = read_list(argv[3]);
  const auto fast_set = read_list(argv[4]);

  gzFile f = in == "-" ? gzdopen(0, "rb") : gzopen(in.c_str(), "rb");
  if (f == nullptr) throw std::runtime_error("cannot open " + in);
  gzbuffer(f, 1 << 20);

  std::vector<Dir> dir(65536);
  std::vector<Stock> st(65536);
  std::vector<std::uint16_t> slow, fast;
  std::vector<NoiiRec> noii;
  noii.reserve(1 << 22);
  std::vector<NoiiBook> nbook;
  nbook.reserve(1 << 20);
  std::vector<CrossRec> cross;
  // Book snapshots owed to NOII records, one queue per latency (each in due order).
  struct Pending {
    Timestamp due;
    std::size_t idx;
    int which;
  };
  std::vector<Pending> pendA, pendB;
  std::size_t ia = 0, ib = 0;

  std::FILE* fslow = std::fopen((out / "snap_slow.bin").string().c_str(), "wb");
  std::FILE* ffast = std::fopen((out / "snap_fast.bin").string().c_str(), "wb");
  Timestamp next_slow = kSnapStart, next_fast = kSnapStart;

  auto book_of = [&](std::uint16_t l) -> tf::OrderBook* {
    auto& s = st[l];
    if (!s.book) s.book = std::make_unique<tf::OrderBook>(64);
    return s.book.get();
  };
  auto write_snaps = [&](std::FILE* fo, const std::vector<std::uint16_t>& ls, Timestamp t) {
    for (auto l : ls) {
      const auto& s = st[l];
      SnapRec r{};
      r.ts = t;
      r.locate = l;
      r.bid = s.pb;
      r.bsz = s.pbs;
      r.ask = s.pa;
      r.asz = s.pas;
      r.volume = s.volume + s.hidden;
      r.signed_vol = s.signed_vol;
      r.ofi = s.ofi;
      r.trades = s.trades;
      std::fwrite(&r, sizeof r, 1, fo);
    }
  };
  auto update_l1 = [&](std::uint16_t l) {
    auto& s = st[l];
    if (!s.tracked) return;
    const auto* b = s.book.get();
    const Price bb = b->best_bid().value_or(0);
    const Price ba = b->best_ask().value_or(0);
    const Qty bs = bb ? b->level_qty(Side::Buy, bb) : 0;
    const Qty as = ba ? b->level_qty(Side::Sell, ba) : 0;
    if (bb != s.pb || bs != s.pbs || ba != s.pa || as != s.pas) {
      if (s.pb != 0 && s.pa != 0 && bb != 0 && ba != 0) {
        const Qty eb = (bb >= s.pb ? bs : 0) - (bb <= s.pb ? s.pbs : 0);
        const Qty ea = (ba <= s.pa ? as : 0) - (ba >= s.pa ? s.pas : 0);
        s.ofi += eb - ea;
      }
      s.pb = bb;
      s.pbs = bs;
      s.pa = ba;
      s.pas = as;
    }
  };
  auto flush_pending = [&](Timestamp now) {
    auto run = [&](std::vector<Pending>& q, std::size_t& i) {
      while (i < q.size() && q[i].due <= now) {
        auto& r = nbook[q[i].idx];
        fill_top(st[noii[r.idx].locate].book.get(), q[i].which == 1 ? r.lat1 : r.lat2);
        ++i;
      }
    };
    run(pendA, ia);
    run(pendB, ib);
  };

  std::vector<std::uint8_t> buf(1 << 22);
  std::size_t have = 0, pos = 0;
  bool eof = false;
  std::uint64_t nmsg = 0;
  const auto t0 = std::chrono::steady_clock::now();
  while (true) {
    if (have - pos < 70000 && !eof) {
      std::memmove(buf.data(), buf.data() + pos, have - pos);
      have -= pos;
      pos = 0;
      const int n = gzread(f, buf.data() + have, static_cast<unsigned>(buf.size() - have));
      if (n < 0) throw std::runtime_error("gzip read error");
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
      if (eof) break;
      continue;
    }
    const std::uint8_t* m = buf.data() + pos + 2;
    pos += 2 + mlen;
    ++nmsg;
    const char type = static_cast<char>(m[0]);
    if (mlen < 11) continue;
    const auto l = static_cast<std::uint16_t>(be(m + 1, 2));
    const auto ts = static_cast<Timestamp>(be(m + 5, 6));
    const std::uint8_t* b = m + 11;

    // Everything stamped before this message is now known: snapshots first.
    flush_pending(ts);
    while (next_slow <= ts && next_slow <= kSnapEnd) {
      write_snaps(fslow, slow, next_slow);
      next_slow += kSlow;
    }
    while (next_fast <= ts && next_fast <= kSnapEnd) {
      write_snaps(ffast, fast, next_fast);
      next_fast += kFast;
    }

    switch (type) {
      case 'R': {
        auto& d = dir[l];
        d.symbol = trim8(b);
        d.market = static_cast<char>(b[8]);
        d.fin_status = static_cast<char>(b[9]);
        d.round_lot = static_cast<std::uint32_t>(be(b + 10, 4));
        d.issue_class = static_cast<char>(b[15]);
        d.luld_tier = static_cast<char>(b[21]);
        d.etp = static_cast<char>(b[22]);
        if (slow_set.count(d.symbol)) slow.push_back(l), st[l].tracked = true;
        if (fast_set.count(d.symbol)) fast.push_back(l), st[l].tracked = true;
        break;
      }
      case 'A':
      case 'F': {
        const Side sd = b[8] == 'S' ? Side::Sell : Side::Buy;
        book_of(l)->add(be(b, 8), sd, static_cast<Price>(be(b + 21, 4)), static_cast<Qty>(be(b + 9, 4)));
        update_l1(l);
        break;
      }
      case 'E':
      case 'C': {
        auto* bk = book_of(l);
        const auto id = be(b, 8);
        const auto q = static_cast<Qty>(be(b + 8, 4));
        const tf::Order* o = bk->find(id);
        const bool printable = type == 'E' || b[20] == 'Y';
        if (o != nullptr && printable) {
          auto& s = st[l];
          s.volume += q;
          ++s.trades;
          // A resting buy executed means a seller crossed the spread.
          s.signed_vol += o->side == Side::Buy ? -q : q;
        }
        bk->execute(id, q);
        update_l1(l);
        break;
      }
      case 'X':
        book_of(l)->cancel(be(b, 8), static_cast<Qty>(be(b + 8, 4)));
        update_l1(l);
        break;
      case 'D':
        book_of(l)->remove(be(b, 8));
        update_l1(l);
        break;
      case 'U': {
        auto* bk = book_of(l);
        const auto old_id = be(b, 8);
        const tf::Order* o = bk->find(old_id);
        if (o != nullptr) {
          bk->replace(old_id, be(b + 8, 8), static_cast<Price>(be(b + 20, 4)), static_cast<Qty>(be(b + 16, 4)));
        }
        update_l1(l);
        break;
      }
      case 'P': {
        auto& s = st[l];
        s.hidden += static_cast<Qty>(be(b + 9, 4));
        ++s.trades;
        break;
      }
      case 'Q': {
        CrossRec r{};
        r.ts = ts;
        r.locate = l;
        r.type = static_cast<char>(b[28]);
        r.shares = static_cast<std::int64_t>(be(b, 8));
        r.price = static_cast<std::int64_t>(be(b + 16, 4));
        const auto* bk = st[l].book.get();
        if (bk != nullptr) {
          r.bid = bk->best_bid().value_or(0);
          r.ask = bk->best_ask().value_or(0);
          r.bsz = r.bid ? bk->level_qty(Side::Buy, r.bid) : 0;
          r.asz = r.ask ? bk->level_qty(Side::Sell, r.ask) : 0;
        }
        cross.push_back(r);
        break;
      }
      case 'I': {
        NoiiRec r{};
        r.ts = ts;
        r.locate = l;
        r.paired = static_cast<std::int64_t>(be(b, 8));
        r.imbalance = static_cast<std::int64_t>(be(b + 8, 8));
        r.dir = static_cast<char>(b[16]);
        r.far_px = static_cast<std::int64_t>(be(b + 25, 4));
        r.near_px = static_cast<std::int64_t>(be(b + 29, 4));
        r.ref_px = static_cast<std::int64_t>(be(b + 33, 4));
        r.cross_type = static_cast<char>(b[37]);
        r.pvi = static_cast<char>(b[38]);
        noii.push_back(r);
        if ((r.dir == 'B' || r.dir == 'S') && r.imbalance >= kMinImb) {
          NoiiBook nb{};
          nb.idx = static_cast<std::uint32_t>(noii.size() - 1);
          nbook.push_back(nb);
          pendA.push_back({ts + kLat1, nbook.size() - 1, 1});
          pendB.push_back({ts + kLat2, nbook.size() - 1, 2});
        }
        break;
      }
      default:
        break;
    }
  }
  gzclose(f);
  flush_pending(std::numeric_limits<Timestamp>::max());
  while (next_slow <= kSnapEnd) {
    write_snaps(fslow, slow, next_slow);
    next_slow += kSlow;
  }
  while (next_fast <= kSnapEnd) {
    write_snaps(ffast, fast, next_fast);
    next_fast += kFast;
  }
  std::fclose(fslow);
  std::fclose(ffast);

  auto dump = [&](const char* name, const void* p, std::size_t sz, std::size_t n) {
    std::FILE* fo = std::fopen((out / name).string().c_str(), "wb");
    std::fwrite(p, sz, n, fo);
    std::fclose(fo);
  };
  dump("noii.bin", noii.data(), sizeof(NoiiRec), noii.size());
  dump("noii_book.bin", nbook.data(), sizeof(NoiiBook), nbook.size());
  dump("cross.bin", cross.data(), sizeof(CrossRec), cross.size());

  std::FILE* fd = std::fopen((out / "directory.csv").string().c_str(), "w");
  std::fprintf(fd, "locate,symbol,market,fin_status,round_lot,issue_class,etp,luld_tier,volume,hidden,trades\n");
  for (std::size_t i = 0; i < dir.size(); ++i) {
    const auto& d = dir[i];
    if (d.symbol.empty()) continue;
    const auto& s = st[i];
    std::fprintf(fd, "%zu,%s,%c,%c,%u,%c,%c,%c,%lld,%lld,%lld\n", i, d.symbol.c_str(), d.market, d.fin_status,
                 d.round_lot, d.issue_class, d.etp, d.luld_tier, static_cast<long long>(s.volume),
                 static_cast<long long>(s.hidden), static_cast<long long>(s.trades));
  }
  std::fclose(fd);
  const double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
  std::cout << "messages " << nmsg << " noii " << noii.size() << " noii_book " << nbook.size() << " crosses " << cross.size() << " slow "
            << slow.size() << " fast " << fast.size() << " seconds " << secs << "\n";
  return 0;
}
