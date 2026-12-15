// tf_extract: stream a (gzipped) Nasdaq TotalView-ITCH 5.0 file once and write
// one .tfev event file per requested symbol, plus a JSON summary.
//
//   tf_extract <itch.gz> <out_dir> SYMBOL [SYMBOL ...]
#include <chrono>
#include <cstdio>
#include <filesystem>
#include <iostream>
#include <map>
#include <string>
#include <vector>

#include "tickforge/event_io.hpp"
#include "tickforge/itch.hpp"

int main(int argc, char** argv) {
  if (argc < 4) {
    std::cerr << "usage: tf_extract <itch[.gz]> <out_dir> SYMBOL [SYMBOL ...]\n";
    return 2;
  }
  const std::string in = argv[1];
  const std::filesystem::path out_dir = argv[2];
  std::vector<std::string> symbols(argv + 3, argv + argc);
  std::filesystem::create_directories(out_dir);

  std::map<std::string, std::vector<tf::Event>> per;
  for (const auto& s : symbols) per[s].reserve(1 << 22);
  const auto t0 = std::chrono::steady_clock::now();
  const tf::itch::Stats st = tf::itch::parse_file(
      in, symbols, [&](const std::string& sym, const tf::Event& e) { per[sym].push_back(e); });
  const double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();

  std::FILE* js = std::fopen((out_dir / "extract.json").string().c_str(), "w");
  std::fprintf(js, "{\n  \"source\": \"%s\",\n  \"messages\": %llu,\n  \"bytes\": %llu,\n",
               std::filesystem::path(in).filename().string().c_str(),
               static_cast<unsigned long long>(st.messages), static_cast<unsigned long long>(st.bytes));
  std::fprintf(js, "  \"unknown_types\": %llu,\n  \"seconds\": %.3f,\n  \"symbols\": {\n",
               static_cast<unsigned long long>(st.unknown_types), secs);
  std::size_t k = 0;
  for (const auto& [sym, ev] : per) {
    const auto path = out_dir / (sym + ".tfev");
    tf::write_events(path.string(), ev);
    std::fprintf(js, "    \"%s\": {\"events\": %zu, \"file\": \"%s\"}%s\n", sym.c_str(), ev.size(),
                 path.filename().string().c_str(), ++k < per.size() ? "," : "");
    std::cout << sym << ": " << ev.size() << " events\n";
  }
  std::fprintf(js, "  }\n}\n");
  std::fclose(js);
  std::cout << "parsed " << st.messages << " ITCH messages (" << static_cast<double>(st.bytes) / 1e9 << " GB uncompressed) in "
            << secs << " s = " << static_cast<double>(st.messages) / secs / 1e6 << " M msg/s\n";
  return 0;
}
