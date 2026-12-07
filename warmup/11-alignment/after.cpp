#include "include/experiment.hpp"

int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<uint64_t> storage(n + 16);
        auto base = reinterpret_cast<uintptr_t>(storage.data());
        auto aligned = (base + 63) & ~uintptr_t(63);
        auto* p = reinterpret_cast<uint64_t*>(aligned) + 0;
        for (size_t i = 0; i < n; ++i) p[i] = i;
        return lab::consume(p, n);
    });
}
