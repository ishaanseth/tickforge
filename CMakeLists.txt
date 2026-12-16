cmake_minimum_required(VERSION 3.20)
project(tickforge VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

option(TICKFORGE_BUILD_TESTS "Build GoogleTest suite" ON)
option(TICKFORGE_BUILD_BENCH "Build Google Benchmark suite" ON)
option(TICKFORGE_BUILD_PYTHON "Build pybind11 module" ON)
option(TICKFORGE_BUILD_TOOLS "Build command-line tools" ON)
option(TICKFORGE_WERROR "Treat warnings as errors" ON)
option(TICKFORGE_SANITIZE "Build with AddressSanitizer and UBSan" OFF)

add_library(tickforge_warnings INTERFACE)
if(MSVC)
  target_compile_options(tickforge_warnings INTERFACE /W4)
else()
  target_compile_options(tickforge_warnings INTERFACE -Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wno-sign-conversion)
  if(TICKFORGE_WERROR)
    target_compile_options(tickforge_warnings INTERFACE -Werror)
  endif()
endif()

if(TICKFORGE_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all)
  add_link_options(-fsanitize=address,undefined)
endif()

find_package(ZLIB REQUIRED)

add_library(tfcore STATIC
  cpp/src/order_book.cpp
  cpp/src/matching_engine.cpp
  cpp/src/itch.cpp
  cpp/src/replay.cpp
  cpp/src/hawkes.cpp
  cpp/src/synthetic.cpp
  cpp/src/backtest.cpp
  cpp/src/quoting.cpp
  cpp/src/execution.cpp
  cpp/src/features.cpp
  cpp/src/hawkes_sumexp.cpp
  cpp/src/queue_reactive.cpp
  cpp/src/queue_maker.cpp
)
target_include_directories(tfcore PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/cpp/include)
target_link_libraries(tfcore PUBLIC ZLIB::ZLIB PRIVATE tickforge_warnings)

if(TICKFORGE_BUILD_TOOLS)
  add_executable(tf_extract cpp/tools/tf_extract.cpp)
  target_link_libraries(tf_extract PRIVATE tfcore tickforge_warnings)
  add_executable(tf_scan cpp/tools/tf_scan.cpp)
  target_link_libraries(tf_scan PRIVATE tfcore tickforge_warnings)
  add_executable(tf_replay cpp/tools/tf_replay.cpp)
  target_link_libraries(tf_replay PRIVATE tfcore tickforge_warnings)
endif()

if(TICKFORGE_BUILD_TESTS)
  enable_testing()
  find_package(GTest QUIET)
  if(NOT GTest_FOUND)
    include(FetchContent)
    FetchContent_Declare(googletest
      URL https://github.com/google/googletest/archive/refs/tags/v1.15.2.tar.gz)
    set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
    FetchContent_MakeAvailable(googletest)
  endif()
  add_executable(tf_tests
    cpp/tests/test_order_book.cpp
    cpp/tests/test_matching_engine.cpp
    cpp/tests/test_itch.cpp
    cpp/tests/test_replay.cpp
    cpp/tests/test_hawkes.cpp
    cpp/tests/test_backtest.cpp
    cpp/tests/test_quoting.cpp
    cpp/tests/test_features.cpp
    cpp/tests/test_hawkes_sumexp.cpp
    cpp/tests/test_queue_reactive.cpp
    cpp/tests/test_queue_maker.cpp
  )
  target_link_libraries(tf_tests PRIVATE tfcore tickforge_warnings GTest::gtest GTest::gtest_main)
  include(GoogleTest)
  gtest_discover_tests(tf_tests DISCOVERY_TIMEOUT 60)
endif()

if(TICKFORGE_BUILD_BENCH)
  find_package(benchmark QUIET)
  if(NOT benchmark_FOUND)
    include(FetchContent)
    set(BENCHMARK_ENABLE_TESTING OFF CACHE BOOL "" FORCE)
    FetchContent_Declare(benchmark
      URL https://github.com/google/benchmark/archive/refs/tags/v1.9.1.tar.gz)
    FetchContent_MakeAvailable(benchmark)
  endif()
  add_executable(tf_bench cpp/bench/bench_core.cpp)
  target_link_libraries(tf_bench PRIVATE tfcore benchmark::benchmark)
  add_executable(tf_latency cpp/bench/latency.cpp)
  target_link_libraries(tf_latency PRIVATE tfcore tickforge_warnings)
endif()

if(TICKFORGE_BUILD_PYTHON)
  find_package(Python 3.10 COMPONENTS Interpreter Development.Module REQUIRED)
  find_package(pybind11 CONFIG REQUIRED)
  pybind11_add_module(_core MODULE bindings/module.cpp)
  target_link_libraries(_core PRIVATE tfcore)
  if(SKBUILD)
    install(TARGETS _core DESTINATION tickforge)
  endif()
endif()
