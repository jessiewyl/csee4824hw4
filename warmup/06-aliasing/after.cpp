#include "include/experiment.hpp"
__attribute__((noinline)) void kernel(float* __restrict__ dst, const float* __restrict__ a, const float* __restrict__ b, size_t n) {
    for (size_t i = 0; i < n; ++i) dst[i] = a[i] + 3.0f * b[i];
}
int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<float> a(n), b(n), c(n);
        for (size_t i = 0; i < n; ++i) { a[i] = float(i % 121); b[i] = float(i % 97); }
        kernel(c.data(), a.data(), b.data(), n);
        uint64_t sum = 0;
        for (auto value : c) sum += uint64_t(value);
        return sum;
    });
}
