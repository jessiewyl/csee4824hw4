#include "include/experiment.hpp"

int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<uint32_t> keys(n);
        for (auto& key : keys) key = uint32_t(lab::random());
        uint64_t sum = 0;
        for (auto key : keys) sum += key;
        return sum;
    });
}
