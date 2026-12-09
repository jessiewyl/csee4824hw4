#include "include/experiment.hpp"

int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<uint32_t> x(n);
        for (size_t i = 0; i < n; ++i) x[i] = (o.random ? lab::random() % 100 : i % 100) + 90;
        uint64_t sum = 0;
        for (auto value : x) {
            if (__builtin_expect(value < 95, 1)) sum += value;
            else sum += 13 * value;
        }
        return sum;
    });
}
