#include <gtest/gtest.h>
#include <zlib.h>

#include <cstdio>
#include <filesystem>
#include <vector>

#include "tickforge/itch.hpp"

namespace itch = tf::itch;
using tf::Event;
using tf::EventType;
using tf::Side;

namespace {
std::vector<Event> decode_all(const std::vector<std::uint8_t>& body) {
  std::vector<Event> out;
  itch::Stats st;
  const bool ok = itch::decode_message(
      body.data(), body.size(), [](std::uint16_t) { return true; },
      [&](const Event& e) { out.push_back(e); }, [](std::uint16_t, std::string_view) {}, st);
  EXPECT_TRUE(ok);
  return out;
}
}  // namespace

TEST(Itch, LengthsMatchSpec) {
  // Every encoder emits exactly the spec length for its type.
  EXPECT_EQ(itch::encode_add(1, 0, 1, Side::Buy, 100, "AAPL", 1).size(),
            static_cast<std::size_t>(itch::message_length('A')));
  EXPECT_EQ(itch::encode_execute(1, 0, 1, 1, 1).size(), static_cast<std::size_t>(itch::message_length('E')));
  EXPECT_EQ(itch::encode_execute_price(1, 0, 1, 1, 1, 1).size(),
            static_cast<std::size_t>(itch::message_length('C')));
  EXPECT_EQ(itch::encode_cancel(1, 0, 1, 1).size(), static_cast<std::size_t>(itch::message_length('X')));
  EXPECT_EQ(itch::encode_delete(1, 0, 1).size(), static_cast<std::size_t>(itch::message_length('D')));
  EXPECT_EQ(itch::encode_replace(1, 0, 1, 2, 1, 1).size(), static_cast<std::size_t>(itch::message_length('U')));
  EXPECT_EQ(itch::encode_directory(1, 0, "AAPL").size(), static_cast<std::size_t>(itch::message_length('R')));
}

TEST(Itch, BigEndianFields) {
  // 48-bit timestamp 0x0102_0304_0506 must land in bytes 5..10.
  const auto b = itch::encode_delete(0x0A0B, 0x010203040506LL, 0x1122334455667788ULL);
  EXPECT_EQ(b[0], 'D');
  EXPECT_EQ(b[1], 0x0A);
  EXPECT_EQ(b[2], 0x0B);
  EXPECT_EQ(b[5], 0x01);
  EXPECT_EQ(b[10], 0x06);
  EXPECT_EQ(b[11], 0x11);
  EXPECT_EQ(b[18], 0x88);
}

TEST(Itch, RoundTripEachType) {
  const tf::Timestamp ts = 34'200'000'000'123LL;
  auto e = decode_all(itch::encode_add(7, ts, 42, Side::Sell, 300, "MSFT", 1234500));
  ASSERT_EQ(e.size(), 1u);
  EXPECT_EQ(e[0].type, static_cast<std::uint8_t>(EventType::Add));
  EXPECT_EQ(e[0].ts, ts);
  EXPECT_EQ(e[0].id, 42u);
  EXPECT_EQ(e[0].side, static_cast<std::uint8_t>(Side::Sell));
  EXPECT_EQ(e[0].qty, 300);
  EXPECT_EQ(e[0].price, 1234500);
  EXPECT_EQ(e[0].locate, 7);

  e = decode_all(itch::encode_execute(7, ts, 42, 100, 999));
  EXPECT_EQ(e[0].type, static_cast<std::uint8_t>(EventType::Execute));
  EXPECT_EQ(e[0].qty, 100);
  EXPECT_EQ(e[0].new_id, 999u);

  e = decode_all(itch::encode_execute_price(7, ts, 42, 50, 1000, 1234400));
  EXPECT_EQ(e[0].type, static_cast<std::uint8_t>(EventType::ExecutePrice));
  EXPECT_EQ(e[0].price, 1234400);

  e = decode_all(itch::encode_cancel(7, ts, 42, 25));
  EXPECT_EQ(e[0].type, static_cast<std::uint8_t>(EventType::Cancel));
  EXPECT_EQ(e[0].qty, 25);

  e = decode_all(itch::encode_delete(7, ts, 42));
  EXPECT_EQ(e[0].type, static_cast<std::uint8_t>(EventType::Delete));

  e = decode_all(itch::encode_replace(7, ts, 42, 43, 400, 1234600));
  EXPECT_EQ(e[0].type, static_cast<std::uint8_t>(EventType::Replace));
  EXPECT_EQ(e[0].id, 42u);
  EXPECT_EQ(e[0].new_id, 43u);
  EXPECT_EQ(e[0].qty, 400);
  EXPECT_EQ(e[0].price, 1234600);
}

TEST(Itch, RejectsTruncatedMessage) {
  auto b = itch::encode_add(1, 0, 1, Side::Buy, 100, "AAPL", 1);
  b.pop_back();
  itch::Stats st;
  EXPECT_FALSE(itch::decode_message(
      b.data(), b.size(), [](std::uint16_t) { return true; }, [](const Event&) {},
      [](std::uint16_t, std::string_view) {}, st));
}

TEST(Itch, ParsesGzipFileAndFiltersSymbols) {
  // Write a small gzip ITCH file with two stocks, interleaved, plus an
  // unrelated message type that must be skipped by length.
  const auto path = std::filesystem::temp_directory_path() / "tf_test_itch.gz";
  gzFile f = gzopen(path.string().c_str(), "wb");
  ASSERT_NE(f, nullptr);
  auto put = [&](const std::vector<std::uint8_t>& body) {
    const auto fr = itch::frame(body);
    gzwrite(f, fr.data(), static_cast<unsigned>(fr.size()));
  };
  put(itch::encode_directory(1, 1, "AAPL"));
  put(itch::encode_directory(2, 2, "MSFT"));
  std::vector<std::uint8_t> sys(12, 0);
  sys[0] = 'S';
  put(sys);
  const int n = 60000;  // ~4.6 MB uncompressed: forces several buffer refills
  for (int i = 0; i < n; ++i) {
    put(itch::encode_add(1, 100 + i, static_cast<tf::OrderId>(2 * i + 1), Side::Buy, 100, "AAPL", 1000000));
    put(itch::encode_add(2, 100 + i, static_cast<tf::OrderId>(2 * i + 2), Side::Sell, 200, "MSFT", 2000000));
  }
  gzclose(f);

  std::vector<Event> got;
  const auto st = itch::parse_file(path.string(), {"MSFT"},
                                   [&](const std::string& sym, const Event& e) {
                                     EXPECT_EQ(sym, "MSFT");
                                     got.push_back(e);
                                   });
  std::filesystem::remove(path);
  EXPECT_EQ(st.messages, static_cast<std::uint64_t>(2 * n + 3));
  ASSERT_EQ(got.size(), static_cast<std::size_t>(n));
  for (int i = 0; i < n; ++i) {
    ASSERT_EQ(got[static_cast<std::size_t>(i)].id, static_cast<tf::OrderId>(2 * i + 2));
    ASSERT_EQ(got[static_cast<std::size_t>(i)].ts, 100 + i);
  }
}
