#include "include/experiment.hpp"
__attribute__((always_inline)) inline uint64_t step(uint64_t x) { return (x * 33) ^ (x >> 7); }
int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        uint64_t x = 9;
        for (size_t i = 0; i < n; ++i) x = step(x);
        return x;
    });
}
