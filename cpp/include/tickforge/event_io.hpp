#pragma once
// .tfev files: a flat little-endian array of tf::Event records (48 bytes each).
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>

#include "tickforge/types.hpp"

namespace tf {

inline std::vector<Event> read_events(const std::string& path) {
  std::FILE* f = std::fopen(path.c_str(), "rb");
  if (f == nullptr) throw std::runtime_error("cannot open " + path);
  std::fseek(f, 0, SEEK_END);
  const long bytes = std::ftell(f);
  std::fseek(f, 0, SEEK_SET);
  if (bytes < 0 || bytes % static_cast<long>(sizeof(Event)) != 0) {
    std::fclose(f);
    throw std::runtime_error("not a .tfev file: " + path);
  }
  std::vector<Event> out(static_cast<std::size_t>(bytes) / sizeof(Event));
  const std::size_t got = std::fread(out.data(), sizeof(Event), out.size(), f);
  std::fclose(f);
  if (got != out.size()) throw std::runtime_error("short read: " + path);
  return out;
}

inline void write_events(const std::string& path, const std::vector<Event>& ev) {
  std::FILE* f = std::fopen(path.c_str(), "wb");
  if (f == nullptr) throw std::runtime_error("cannot write " + path);
  const std::size_t put = std::fwrite(ev.data(), sizeof(Event), ev.size(), f);
  std::fclose(f);
  if (put != ev.size()) throw std::runtime_error("short write: " + path);
}

}  // namespace tf
