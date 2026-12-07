#pragma once
#include "perf_control.hpp"
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace lab {
using Clock = std::chrono::steady_clock;
inline volatile uint64_t observed = 0;
struct Options { size_t n = 1048576; int repeats = 5; bool random = true; int threads = 2; };
inline Options options(int argc, char** argv) {
    Options o;
    for (int i = 1; i < argc; ++i) {
        std::string key = argv[i];
        if (key == "--help") {
            std::cout << "--n ELEMENTS --repeats COUNT --distribution random|regular --threads COUNT\n";
            std::exit(0);
        }
        if (++i == argc) throw std::runtime_error("missing option value");
        std::string value = argv[i];
        if (key == "--n") { if (value.empty() || value[0] == '-') throw std::runtime_error("invalid n"); o.n = std::stoull(value); }
        else if (key == "--repeats") o.repeats = std::stoi(value);
        else if (key == "--threads") o.threads = std::stoi(value);
        else if (key == "--distribution") {
            if (value != "random" && value != "regular") throw std::runtime_error("invalid distribution");
            o.random = value == "random";
        } else throw std::runtime_error("unknown option: " + key);
    }
    if (o.n < 2 || o.n > 10000000 || o.repeats < 1 || o.repeats > 10000 || o.threads < 1 || o.threads > 8)
        throw std::runtime_error("dimensions out of range");
    return o;
}
inline uint64_t state;
inline uint64_t random() {
    uint64_t x = (state += 0x9e3779b97f4a7c15ULL);
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
inline Clock::time_point start_measurement() {
    perf_control().command("enable\n");
    return Clock::now();
}
inline void result(const char* scope, int rep, size_t n, Clock::time_point start, uint64_t sum) {
    auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - start).count();
    perf_control().command("disable\n");
    observed = sum;
    std::cout << "scope=" << scope << " rep=" << rep << " n=" << n << " ns=" << ns << " checksum=" << sum << '\n';
}
template<class Function> int run(int argc, char** argv, Function kernel) {
    auto o = options(argc, argv);
    for (int r = 0; r < o.repeats; ++r) {
        state = 314159;
        auto start = start_measurement();
        auto sum = kernel(o);
        result("setup+kernel+cleanup", r, o.n, start, sum);
    }
    return 0;
}
inline uint64_t consume(const uint64_t* p, size_t n, size_t stride = 1) {
    uint64_t sum = 0;
    for (size_t i = 0; i < n; i += stride) sum += p[i];
    return sum;
}
} // namespace lab
