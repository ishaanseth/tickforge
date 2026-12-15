#pragma once
// Open-addressing hash map from 64-bit order ids to 32-bit pool slots.
// Linear probing with backward-shift deletion (no tombstones), power-of-two
// capacity, max load 0.5. Faster and far more cache-friendly than
// std::unordered_map for the add/cancel-heavy order book workload.
#include <cstdint>
#include <vector>

namespace tf {

class FlatIdMap {
 public:
  static constexpr std::uint32_t kNotFound = 0xFFFFFFFFu;

  explicit FlatIdMap(std::size_t initial_capacity = 1024) { rehash(round_up(initial_capacity)); }

  [[nodiscard]] std::uint32_t find(std::uint64_t key) const noexcept {
    std::size_t i = slot(key);
    while (true) {
      const Entry& e = table_[i];
      if (!e.used) return kNotFound;
      if (e.key == key) return e.value;
      i = (i + 1) & mask_;
    }
  }

  // Returns false if the key already exists.
  bool insert(std::uint64_t key, std::uint32_t value) {
    if ((size_ + 1) * 2 > table_.size()) rehash(table_.size() * 2);
    std::size_t i = slot(key);
    while (table_[i].used) {
      if (table_[i].key == key) return false;
      i = (i + 1) & mask_;
    }
    table_[i] = Entry{key, value, true};
    ++size_;
    return true;
  }

  bool erase(std::uint64_t key) noexcept {
    std::size_t i = slot(key);
    while (true) {
      if (!table_[i].used) return false;
      if (table_[i].key == key) break;
      i = (i + 1) & mask_;
    }
    // Backward-shift deletion keeps probe chains intact without tombstones.
    std::size_t j = i;
    while (true) {
      j = (j + 1) & mask_;
      if (!table_[j].used) break;
      const std::size_t home = slot(table_[j].key);
      const bool movable = (i <= j) ? (home <= i || home > j) : (home <= i && home > j);
      if (movable) {
        table_[i] = table_[j];
        i = j;
      }
    }
    table_[i].used = false;
    --size_;
    return true;
  }

  [[nodiscard]] std::size_t size() const noexcept { return size_; }

  void clear() {
    for (auto& e : table_) e.used = false;
    size_ = 0;
  }

 private:
  struct Entry {
    std::uint64_t key = 0;
    std::uint32_t value = 0;
    bool used = false;
  };

  static std::size_t round_up(std::size_t n) {
    std::size_t c = 16;
    while (c < n) c <<= 1;
    return c;
  }

  [[nodiscard]] std::size_t slot(std::uint64_t key) const noexcept {
    // splitmix64 finaliser: ITCH ids are sequential, so they need mixing.
    std::uint64_t z = key + 0x9E3779B97F4A7C15ULL;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    z ^= z >> 31;
    return static_cast<std::size_t>(z) & mask_;
  }

  void rehash(std::size_t new_cap) {
    std::vector<Entry> old;
    old.swap(table_);
    table_.assign(new_cap, Entry{});
    mask_ = new_cap - 1;
    size_ = 0;
    for (const auto& e : old) {
      if (e.used) insert(e.key, e.value);
    }
  }

  std::vector<Entry> table_;
  std::size_t mask_ = 0;
  std::size_t size_ = 0;
};

}  // namespace tf
