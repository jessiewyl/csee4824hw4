#include "include/experiment.hpp"

int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<uint32_t> x(n), y(n, uint32_t(n / 2));
        for (size_t i = 0; i < n; ++i) x[i] = o.random ? uint32_t(lab::random()) : uint32_t(i);
        uint64_t sum = 0;
        for (size_t i = 0; i < n; ++i) {
            if (x[i] > y[i]) sum += x[i]; else sum += y[i];
        }
        return sum;
    });
}
