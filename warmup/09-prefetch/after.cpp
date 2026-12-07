#include "include/experiment.hpp"

int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<uint32_t> next(n);
        for (size_t i = 0; i < n; ++i) next[i] = uint32_t((i + 1) % n);
        uint32_t p = 0;
        uint64_t sum = 0;
        for (size_t i = 0; i < n; ++i) {
            __builtin_prefetch(&next[next[p]], 0, 1);
            p = next[p];
            sum += p;
        }
        return sum;
    });
}
