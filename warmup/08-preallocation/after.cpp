#include "include/experiment.hpp"

int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<uint32_t> values;
        values.reserve(n);
        for (size_t i = 0; i < n; ++i) values.push_back(uint32_t(i));
        uint64_t sum = values.size();
        for (auto value : values) sum += value;
        return sum;
    });
}
